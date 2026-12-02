"""Planilla anual de montos de las prestaciones (COR-06, 02-12-2026).

Pilar ofreció que CEPA suba cada año la planilla de montos. Sin planilla real todavía, se
acepta lo mínimo: código y/o glosa de la prestación y el monto (opcional: año, IVA y monto
total). Se lee con las mismas defensas que la planilla de retiros (QA-013): tope de tamaño,
filas y columnas, encabezados por nombre exacto normalizado y errores claros.

Cruce con el Ambulatorio (``Tarifario``): por año de la atención, primero por código de la
prestación y, si no, por glosa normalizada. Una fila con varias prestaciones (« / ») lleva la
suma, solo si todas tienen monto; si alguna falta, el monto queda vacío. El monto se
multiplica por la cantidad de la fila.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.monto_prestacion import MontoPrestacion
from app.services.retiros_externalizado import PlanillaInvalida, _encabezado, _filas_crudas

MAX_FILAS = 5_000
SEPARADOR = " / "

_COLUMNAS = {
    "codigo": (
        "codigo", "codigo prestacion", "codigo de prestacion", "cod prestacion", "codigo isl",
        "cod", "cod isl",
    ),
    "glosa": (
        "glosa", "glosa prestacion", "glosa de prestacion", "prestacion", "descripcion",
        "nombre prestacion", "nombre de prestacion",
    ),
    "anio": ("ano", "anio", "periodo", "vigencia"),
    "monto_neto": ("monto", "monto neto", "valor", "valor neto", "arancel", "precio", "neto"),
    "iva": ("iva", "monto iva"),
    "monto_total": ("monto total", "total", "valor total"),
}
_CONECTORES = {"de", "del", "la", "el", "y", "a", "en"}


def clave_codigo(codigo: object) -> str | None:
    texto = re.sub(r"[^0-9a-z]", "", str(codigo or "").casefold())
    return texto[:40] or None


def clave_glosa(glosa: object) -> str | None:
    base = unicodedata.normalize("NFD", str(glosa or ""))
    sin = "".join(c for c in base if unicodedata.category(c) != "Mn").casefold()
    palabras = [p for p in re.findall(r"[a-z0-9]+", sin) if p not in _CONECTORES]
    return " ".join(palabras)[:200] or None


def _monto(valor: object) -> int | None:
    """Monto en pesos: acepta números de Excel y textos como «$ 12.345» o «12.345,50»."""
    if valor is None or valor == "":
        return None
    if isinstance(valor, (int, float)):
        return round(valor)
    texto = re.sub(r"[^0-9,]", "", str(valor))
    entero = texto.split(",")[0]
    if not entero:
        raise ValueError(f"monto no numérico «{valor}»")
    return int(entero)


def _anio(valor: object) -> int | None:
    if valor is None or valor == "":
        return None
    if isinstance(valor, datetime):
        return valor.year
    m = re.search(r"\b(20\d{2})\b", str(valor).replace(".0", ""))
    if not m:
        raise ValueError(f"año no reconocido «{valor}»")
    return int(m.group(1))


@dataclass
class FilaMonto:
    fila: int
    codigo: str | None
    glosa: str | None
    monto_neto: int
    iva: int | None = None
    monto_total: int | None = None


@dataclass
class LecturaMontos:
    filas: list[FilaMonto] = field(default_factory=list)
    errores: list[str] = field(default_factory=list)


def _mapear(celdas: list[object]) -> dict[str, int]:
    textos = [_encabezado(c) for c in celdas]
    mapa: dict[str, int] = {}
    for campo, claves in _COLUMNAS.items():
        for i, t in enumerate(textos):
            if i not in mapa.values() and t in claves:
                mapa[campo] = i
                break
    return mapa


def leer_planilla(contenido: bytes, nombre: str, anio: int) -> LecturaMontos:
    """Filas de la planilla para ``anio``. Si trae columna Año, las de otro año se omiten."""
    crudas = _filas_crudas(contenido, nombre)
    mapa: dict[str, int] = {}
    inicio = 0
    for i, celdas in enumerate(crudas[:15]):  # el encabezado puede no estar en la fila 1
        candidato = _mapear(celdas)
        if "monto_neto" in candidato and ({"codigo", "glosa"} & candidato.keys()):
            mapa, inicio = candidato, i + 1
            break
    if not mapa:
        raise PlanillaInvalida(
            "No se encontraron las columnas de la planilla de montos: se necesita «Código» o "
            "«Glosa» de la prestación y «Monto» (opcionales: «Año», «IVA», «Monto total»)."
        )
    res = LecturaMontos()
    otros_anios = 0
    vistos: set[tuple[str | None, str | None]] = set()
    for n, celdas in enumerate(crudas[inicio:], start=inicio + 1):
        if len(res.filas) >= MAX_FILAS:
            res.errores.append(f"Se leyeron solo las primeras {MAX_FILAS} filas.")
            break
        if all(c is None or str(c).strip() == "" for c in celdas):
            continue
        get = lambda campo: celdas[mapa[campo]] if campo in mapa and mapa[campo] < len(celdas) else None  # noqa: E731
        codigo = str(get("codigo") or "").strip()[:40] or None
        glosa = str(get("glosa") or "").strip()[:200] or None
        if not (clave_codigo(codigo) or clave_glosa(glosa)):
            res.errores.append(f"Fila {n}: sin código ni glosa de la prestación.")
            continue
        try:
            fila_anio = _anio(get("anio"))
            neto = _monto(get("monto_neto"))
            iva = _monto(get("iva"))
            total = _monto(get("monto_total"))
        except ValueError as exc:
            res.errores.append(f"Fila {n}: {exc}.")
            continue
        if fila_anio is not None and fila_anio != anio:
            otros_anios += 1
            continue
        if neto is None:
            res.errores.append(f"Fila {n}: sin monto.")
            continue
        clave = (clave_codigo(codigo), clave_glosa(glosa))
        if clave in vistos:
            res.errores.append(f"Fila {n}: prestación repetida; se usa la última.")
        vistos.add(clave)
        res.filas.append(FilaMonto(n, codigo, glosa, neto, iva, total))
    if otros_anios:
        res.errores.append(f"{otros_anios} fila(s) de otro año no se cargaron (se cargó {anio}).")
    return res


def guardar_anio(db: Session, anio: int, filas: list[FilaMonto], actor: str) -> None:
    """Reemplaza los montos del año con los de la planilla."""
    db.execute(delete(MontoPrestacion).where(MontoPrestacion.anio == anio))
    ahora = datetime.now(timezone.utc)
    db.add_all(
        MontoPrestacion(
            anio=anio, fila=f.fila, codigo=f.codigo, glosa=f.glosa,
            clave_codigo=clave_codigo(f.codigo), clave_glosa=clave_glosa(f.glosa),
            monto_neto=f.monto_neto, iva=f.iva, monto_total=f.monto_total,
            cargado_por=actor[:80], cargado_en=ahora,
        )
        for f in filas
    )
    db.flush()


def anios_cargados(db: Session) -> list[tuple[int, int, datetime]]:
    """(año, filas, última carga), del más reciente al más antiguo."""
    return [
        (a, n, c)
        for a, n, c in db.execute(
            select(MontoPrestacion.anio, func.count(), func.max(MontoPrestacion.cargado_en))
            .group_by(MontoPrestacion.anio)
            .order_by(MontoPrestacion.anio.desc())
        ).all()
    ]


@dataclass(frozen=True)
class Monto:
    neto: int
    iva: int | None
    total: int | None


class Tarifario:
    """Montos de los años pedidos, indexados por código y por glosa normalizados."""

    def __init__(self, db: Session, anios: set[int]) -> None:
        self.por_codigo: dict[tuple[int, str], Monto] = {}
        self.por_glosa: dict[tuple[int, str], Monto] = {}
        if not anios:
            return
        for m in db.scalars(
            select(MontoPrestacion)
            .where(MontoPrestacion.anio.in_(sorted(anios)))
            .order_by(MontoPrestacion.anio, MontoPrestacion.fila)
        ):
            monto = Monto(m.monto_neto, m.iva, m.monto_total)
            if m.clave_codigo:
                self.por_codigo[(m.anio, m.clave_codigo)] = monto
            if m.clave_glosa:
                self.por_glosa[(m.anio, m.clave_glosa)] = monto

    def _buscar(self, anio: int, valores: str | None, indice, clave) -> list[Monto] | None:
        partes = [p for p in (valores or "").split(SEPARADOR) if p.strip()]
        if not partes:
            return None
        encontrados = [indice.get((anio, clave(p))) for p in partes]
        return None if any(m is None for m in encontrados) else encontrados

    def monto(self, anio: int, codigo: str | None, glosa: str | None, cantidad: int = 1) -> Monto | None:
        montos = self._buscar(anio, codigo, self.por_codigo, clave_codigo) or self._buscar(
            anio, glosa, self.por_glosa, clave_glosa
        )
        if not montos:
            return None
        k = max(cantidad, 1)
        iva = sum(m.iva for m in montos) * k if all(m.iva is not None for m in montos) else None
        total = sum(m.total for m in montos) * k if all(m.total is not None for m in montos) else None
        return Monto(sum(m.neto for m in montos) * k, iva, total)
