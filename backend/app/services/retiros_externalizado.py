"""Planilla mensual de retiros de Externalizado y su cruce con los fármacos (QA-013, QA 25-11).

CEPA sube cada mes la planilla de Externalizado (RUT, paciente, medicamento, cantidad, fecha de
retiro). Se guarda por mes (``retiro_externalizado``) y el reporte Externalizado marca cada
fármaco registrado en SIGE ese mes, cruzando por RUT y medicamento:

- **Retirado**: la planilla trae el medicamento con fecha de retiro (y cantidad > 0 si viene).
- **Retiro parcial**: lo retirado en el mes es menor que la «cantidad indicada» (columna
  opcional de la planilla). Varias entregas del mismo fármaco no lo vuelven parcial.
- **No retirado**: el medicamento no aparece en la planilla del mes o aparece sin retiro.
- Sin planilla cargada para ese mes: sin estado (None).

El medicamento es texto libre en los dos lados: coinciden si comparten el principio activo
(palabras de la canasta del Convenio 002), sin contar formas farmacéuticas, sales ni genéricos
(«ácido», «clorhidrato»…). Los encabezados se reconocen por nombre exacto normalizado.
"""

from __future__ import annotations

import csv
import io
import re
import unicodedata
from dataclasses import dataclass, field
from itertools import islice
from datetime import date, datetime, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.farmaco_convenio import RetiroExternalizado

RETIRADO = "Retirado"
NO_RETIRADO = "No retirado"
RETIRO_PARCIAL = "Retiro parcial"

MAX_FILAS = 20_000

_NO_SIGNIFICATIVAS = {
    "comprimido", "comprimidos", "comp", "tableta", "tabletas", "tabl", "capsula", "capsulas",
    "caps", "jarabe", "gotas", "solucion", "oral", "liberacion", "prolongada", "recubierto",
    "recubiertos", "recu", "envase", "caja", "unidad", "unidades", "retard", "forte",
    # Sales y genéricos: no identifican el principio activo («ácido valproico» ≠ «ácido fólico»,
    # «sertralina clorhidrato» ≠ «fluoxetina clorhidrato»).
    "acido", "clorhidrato", "hidrocloruro", "sodico", "sodio", "potasico", "potasio", "calcico",
    "calcio", "magnesico", "maleato", "fumarato", "hemifumarato", "succinato", "bromhidrato",
    "mesilato", "besilato", "oxalato", "citrato", "tartrato", "monohidrato", "dihidrato",
}

class PlanillaInvalida(ValueError):
    """La planilla no se puede leer o no trae las columnas mínimas."""


@dataclass
class FilaPlanilla:
    fila: int
    rut: str
    paciente: str | None
    medicamento: str
    cantidad: int | None
    fecha_retiro: date | None
    cantidad_indicada: int | None = None


@dataclass
class ResultadoLectura:
    filas: list[FilaPlanilla] = field(default_factory=list)
    errores: list[str] = field(default_factory=list)


def _clave(texto: str) -> str:
    base = unicodedata.normalize("NFD", str(texto))
    sin = "".join(c for c in base if unicodedata.category(c) != "Mn")
    return " ".join(sin.casefold().split())


def normalizar_rut(valor: object) -> str | None:
    if valor is None:
        return None
    limpio = re.sub(r"[^0-9kK]", "", str(valor).split(".")[0] if isinstance(valor, float) else str(valor))
    return limpio.upper() if len(limpio) >= 2 else None


def palabras(medicamento: str) -> set[str]:
    return {
        p for p in re.findall(r"[a-z]+", _clave(medicamento))
        if len(p) >= 5 and p not in _NO_SIGNIFICATIVAS
    }


def mismo_medicamento(a: str, b: str, principios: frozenset[str] = frozenset()) -> bool:
    """Mismo principio activo. Con el catálogo de principios (canasta Convenio 002), deben
    compartir una palabra que sea principio activo; si ninguno de los dos nombra uno conocido
    (p. ej. una marca), basta una palabra significativa en común."""
    pa, pb = palabras(a), palabras(b)
    comunes = pa & pb
    if not comunes:
        return False
    if principios and (pa & principios or pb & principios):
        return bool(comunes & principios)
    return True


# ── Lectura ────────────────────────────────────────────────────────────────────

# Encabezados aceptados (normalizados: sin tildes, minúsculas, «_» y signos como espacio).
# Coincidencia exacta: «Fecha receta», «Nombre medicamento» o «Retiro (S/N)» no se confunden.
_COLUMNAS = {
    "rut": ("rut", "rut paciente", "rut beneficiario", "run"),
    "paciente": ("paciente", "nombre", "nombre paciente", "nombre beneficiario", "beneficiario"),
    "medicamento": (
        "medicamento", "farmaco", "producto", "glosa", "glosa prestacion", "descripcion",
        "nombre medicamento", "medicamento retirado", "nombre farmaco",
    ),
    "cantidad_indicada": ("cantidad indicada", "cantidad recetada", "cantidad solicitada", "cantidad prescrita"),
    "cantidad": ("cantidad", "cantidad retirada", "cantidad dispensada", "cantidad entregada", "unidades"),
    "fecha_retiro": (
        "fecha retiro", "fecha de retiro", "fecha dispensacion", "fecha de dispensacion",
        "fecha entrega", "fecha de entrega",
    ),
}


def _encabezado(celda: object) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", _clave(str(celda or "")).replace("_", " ")))


def _mapear_encabezado(celdas: list[object]) -> dict[str, int] | None:
    textos = [_encabezado(c) for c in celdas]
    mapa: dict[str, int] = {}
    for campo, claves in _COLUMNAS.items():
        for i, t in enumerate(textos):
            if i not in mapa.values() and t in claves:
                mapa[campo] = i
                break
    return mapa if {"rut", "medicamento"} <= mapa.keys() else None


def _fecha(valor: object) -> date | None:
    if valor is None or valor == "":
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    texto = str(valor).strip()
    for formato in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d", "%d-%m-%y", "%d/%m/%y"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    raise ValueError(f"fecha no reconocida «{texto}»")


def _entero(valor: object) -> int | None:
    if valor is None or valor == "":
        return None
    try:
        return int(float(str(valor).replace(",", ".")))
    except ValueError as exc:
        raise ValueError(f"cantidad no numérica «{valor}»") from exc


MAX_COLUMNAS = 40
_MAX_FILAS_LEIDAS = MAX_FILAS + 15  # + filas antes del encabezado
MAX_XML_HOJA = 60 * 1024 * 1024  # tamaño descomprimido máximo de la hoja (anti zip bomb)


def _filas_crudas(contenido: bytes, nombre: str) -> list[list[object]]:
    """Filas de la planilla, con tope de filas y columnas (no se lee más de lo necesario)."""
    if nombre.lower().endswith(".csv"):
        try:
            texto = contenido.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto = contenido.decode("cp1252", errors="replace")  # CSV guardado por Excel en Windows
        try:
            dialecto = csv.Sniffer().sniff(texto[:2048], delimiters=",;\t")
        except csv.Error:
            dialecto = csv.excel
        lector = csv.reader(io.StringIO(texto), dialecto)
        return [list(r)[:MAX_COLUMNAS] for r in islice(lector, _MAX_FILAS_LEIDAS)]
    import zipfile

    from openpyxl import load_workbook

    try:
        with zipfile.ZipFile(io.BytesIO(contenido)) as z:
            if sum(i.file_size for i in z.infolist()) > MAX_XML_HOJA:
                raise PlanillaInvalida("La planilla es demasiado grande una vez descomprimida.")
        wb = load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
    except PlanillaInvalida:
        raise
    except Exception as exc:  # noqa: BLE001 - cualquier archivo ilegible es inválido
        raise PlanillaInvalida("No se pudo leer el Excel.") from exc
    try:
        ws = wb.worksheets[0]
        filas = ws.iter_rows(max_col=MAX_COLUMNAS, values_only=True)
        return [list(r) for r in islice(filas, _MAX_FILAS_LEIDAS)]
    finally:
        wb.close()


def leer_planilla(contenido: bytes, nombre: str) -> ResultadoLectura:
    crudas = _filas_crudas(contenido, nombre)
    mapa = None
    inicio = 0
    for i, celdas in enumerate(crudas[:15]):  # el encabezado puede no estar en la fila 1
        mapa = _mapear_encabezado(celdas)
        if mapa:
            inicio = i + 1
            break
    if not mapa:
        raise PlanillaInvalida(
            "No se encontraron las columnas RUT y Medicamento en las primeras filas de la planilla."
        )
    if "fecha_retiro" not in mapa:
        raise PlanillaInvalida(
            "Falta la columna «Fecha de retiro» (se acepta también «Fecha dispensación» o «Fecha entrega»)."
        )
    res = ResultadoLectura()
    if "cantidad" not in mapa:
        res.errores.append(
            "La planilla no trae columna Cantidad: cada medicamento encontrado se toma como retirado completo."
        )
    for n, celdas in enumerate(crudas[inicio:], start=inicio + 1):
        if len(res.filas) >= MAX_FILAS:
            res.errores.append(f"Se leyeron solo las primeras {MAX_FILAS} filas.")
            break
        get = lambda campo: celdas[mapa[campo]] if campo in mapa and mapa[campo] < len(celdas) else None  # noqa: E731
        if all(c is None or str(c).strip() == "" for c in celdas):
            continue
        rut = normalizar_rut(get("rut"))
        medicamento = str(get("medicamento") or "").strip()
        if not rut or not medicamento:
            res.errores.append(f"Fila {n}: falta el RUT o el medicamento.")
            continue
        # Una fecha o cantidad ilegible no descarta la fila: se guarda sin ese dato y se avisa.
        valores = {}
        for campo, leer in (("cantidad", _entero), ("fecha_retiro", _fecha), ("cantidad_indicada", _entero)):
            try:
                valores[campo] = leer(get(campo))
            except ValueError as exc:
                valores[campo] = None
                res.errores.append(f"Fila {n}: {exc}; se guardó sin ese dato.")
        res.filas.append(
            FilaPlanilla(
                fila=n,
                rut=rut,
                paciente=(str(get("paciente")).strip()[:160] or None) if get("paciente") else None,
                medicamento=medicamento[:200],
                **valores,
            )
        )
    return res


def guardar_mes(db: Session, mes: str, filas: list[FilaPlanilla], actor: str) -> None:
    """Reemplaza las filas del mes con las de la planilla."""
    db.execute(delete(RetiroExternalizado).where(RetiroExternalizado.mes == mes))
    ahora = datetime.now(timezone.utc)
    db.add_all(
        RetiroExternalizado(
            mes=mes, fila=f.fila, rut=f.rut, paciente=f.paciente, medicamento=f.medicamento,
            cantidad=f.cantidad, cantidad_indicada=f.cantidad_indicada,
            fecha_retiro=f.fecha_retiro, cargado_por=actor[:80], cargado_en=ahora,
        )
        for f in filas
    )
    db.flush()


def meses_cargados(db: Session) -> list[tuple[str, int, datetime]]:
    return [
        (m, n, c)
        for m, n, c in db.execute(
            select(RetiroExternalizado.mes, func.count(), func.max(RetiroExternalizado.cargado_en))
            .group_by(RetiroExternalizado.mes)
            .order_by(RetiroExternalizado.mes.desc())
        ).all()
    ]


# ── Cruce ──────────────────────────────────────────────────────────────────────


@dataclass
class EstadoRetiro:
    estado: str | None
    detalle: str | None


def _mes(d: date) -> str:
    return f"{d.year:04d}-{d.month:02d}"


class CruceRetiros:
    """Retiros de los meses pedidos, agrupados por RUT, para marcar cada fármaco."""

    def __init__(self, db: Session, meses: set[str]):
        self.meses_con_planilla: set[str] = set()
        self.principios: frozenset[str] = frozenset()
        self.por_rut: dict[tuple[str, str], list[RetiroExternalizado]] = {}
        if not meses:
            return
        for r in db.scalars(select(RetiroExternalizado).where(RetiroExternalizado.mes.in_(sorted(meses)))):
            self.meses_con_planilla.add(r.mes)
            self.por_rut.setdefault((r.mes, r.rut), []).append(r)
        if self.meses_con_planilla:
            from app.models.farmaco_convenio import FarmacoCanasta

            self.principios = frozenset(
                p for pa in db.scalars(select(FarmacoCanasta.principio_activo).distinct()) if pa
                for p in palabras(pa)
            )

    def estado(self, rut: str | None, medicamento: str, fecha: date) -> EstadoRetiro:
        mes = _mes(fecha)
        if mes not in self.meses_con_planilla:
            return EstadoRetiro(None, None)
        clave = normalizar_rut(rut)
        filas = [
            r for r in self.por_rut.get((mes, clave or ""), [])
            if mismo_medicamento(r.medicamento, medicamento, self.principios)
        ]
        if not filas:
            return EstadoRetiro(NO_RETIRADO, "No aparece en la planilla del mes")
        retiradas = [r for r in filas if r.fecha_retiro is not None and (r.cantidad is None or r.cantidad > 0)]
        if not retiradas:
            return EstadoRetiro(NO_RETIRADO, "En la planilla, sin retiro")
        fechas = sorted({r.fecha_retiro for r in retiradas})
        detalle = ", ".join(f.strftime("%d-%m-%Y") for f in fechas)
        # Parcial solo por cantidad: se retiró menos de lo indicado. Varias filas del mismo
        # fármaco (entregas separadas) no inventan un retiro parcial.
        retirado = sum(r.cantidad or 0 for r in retiradas)
        indicado = max((r.cantidad_indicada or 0 for r in filas), default=0)
        if indicado and all(r.cantidad is not None for r in retiradas) and retirado < indicado:
            return EstadoRetiro(RETIRO_PARCIAL, f"{detalle} · {retirado} de {indicado}")
        return EstadoRetiro(RETIRADO, detalle)
