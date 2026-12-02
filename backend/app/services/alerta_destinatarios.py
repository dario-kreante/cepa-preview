"""Destinatarios de correo por tipo de alerta (COR-02, correo de Pilar del 01-12-2026).

Las alertas no se asignan a una persona (van al panel general). El correo de cada alerta sin
destinatario propio se envía a los destinatarios activos de su tipo. Coordinación los mantiene
(alta, cambio por reemplazo, desactivación) o importa la planilla «Equipo administrativo
CEPA-SIGE» (columnas Nombre, Tipo alerta, Correo genérico, Correo utalca, Programa).

La columna «Tipo alerta» es texto libre: se traduce a tipos del sistema por palabras clave
(``PALABRAS_CLAVE``). Lo que no tiene un tipo de alerta en el SIGE (ingresos, anulaciones,
recepcionados sin atención, auditoría, número de sesión) se informa como no reconocido.
"""

from __future__ import annotations

import io
import re
import unicodedata
from dataclasses import dataclass, field

from sqlalchemy import select, true
from sqlalchemy.orm import Session

from app.domain.enums_alertas import TipoAlerta as T
from app.models.config_alerta import AlertaDestinatario

# Fragmento (sin tildes, minúsculas) → tipos del sistema.
PALABRAS_CLAVE: dict[str, tuple[str, ...]] = {
    "reca": (T.RECA_POR_SOLICITAR.value,),
    "reintegro": (
        T.PROYECCION_REINTEGRO.value, T.PENDIENTE_REMITIR_ISL.value, T.LICENCIA_SIN_REINTEGRO.value,
    ),
    "odas": (T.ODA_POR_VENCER.value, T.CITA_FUERA_DE_ODA.value),
    "ept": (T.PLAZO_EPT.value, T.PLAZO_ISL.value, T.PLAZO_INSUMOS_EPT.value),
    "inasistencia": (T.INASISTENCIA.value, T.POSIBLE_ENCUADRE.value),
    "pendientes de folio": (T.PACIENTE_PENDIENTE_FOLIO.value,),
    "licencia": (T.VENCIMIENTO_LICENCIA.value, T.LICENCIA_EN_CONTROL.value, T.GAF_LICENCIA.value),
    "receta": (T.RECETA_POR_RENOVAR.value, T.RECETA_EN_CONTROL.value),
    "proximo control": (T.CONTROL_MEDICO.value,),
}
SIN_TIPO = ("ingresos", "anulaciones", "recepcionados sin atencion", "auditoria", "numero de controles",
            "numeros de sesion", "sin alerta")


def _clave(texto: object) -> str:
    base = unicodedata.normalize("NFD", str(texto or ""))
    return " ".join("".join(c for c in base if unicodedata.category(c) != "Mn").casefold().split())


def tipos_de_texto(texto: str) -> tuple[set[str], list[str]]:
    """(tipos reconocidos, partes sin tipo en el SIGE) de la columna «Tipo alerta»."""
    t = _clave(texto)
    tipos: set[str] = set()
    for clave, valores in PALABRAS_CLAVE.items():
        if clave in t:
            tipos.update(valores)
    sin = [s for s in SIN_TIPO if s in t]
    return tipos, sin


def correos_de_tipo(db: Session, tipo: str) -> list[str]:
    return list(
        db.scalars(
            select(AlertaDestinatario.correo)
            .where(AlertaDestinatario.tipo == tipo, AlertaDestinatario.activo == true())
            .order_by(AlertaDestinatario.correo)
        )
    )


@dataclass
class ResultadoImportacion:
    creados: int = 0
    actualizados: int = 0
    sin_tipo: list[str] = field(default_factory=list)
    errores: list[str] = field(default_factory=list)


MAX_XML_PLANILLA = 20 * 1024 * 1024
_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def importar_planilla(db: Session, contenido: bytes, actor: str, max_filas: int = 500) -> ResultadoImportacion:
    """Crea o reactiva destinatarios desde la planilla. No borra los que ya existen."""
    from itertools import islice

    from openpyxl import load_workbook

    import zipfile

    try:
        with zipfile.ZipFile(io.BytesIO(contenido)) as z:  # anti zip bomb: la planilla es pequeña
            if sum(i.file_size for i in z.infolist()) > MAX_XML_PLANILLA:
                raise ValueError("La planilla es demasiado grande una vez descomprimida.")
        wb = load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
        filas = [list(r) for r in islice(wb.worksheets[0].iter_rows(max_col=20, values_only=True), max_filas + 1)]
        wb.close()
    except ValueError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ValueError("No se pudo leer el Excel.") from exc
    if not filas:
        raise ValueError("La planilla está vacía.")
    enc = [_clave(c) for c in filas[0]]

    def col(*nombres: str) -> int | None:
        for n in nombres:
            if n in enc:
                return enc.index(n)
        return None

    i_nombre, i_tipo = col("nombre"), col("tipo alerta", "tipo de alerta")
    i_generico, i_utalca, i_prog = col("correo generico"), col("correo utalca", "correo"), col("programa")
    if i_nombre is None or i_tipo is None or (i_generico is None and i_utalca is None):
        raise ValueError("Faltan columnas: se esperan Nombre, Tipo alerta y Correo genérico o Correo utalca.")
    res = ResultadoImportacion()
    for n, fila in enumerate(filas[1:], start=2):
        get = lambda i: (str(fila[i]).strip().replace("\xa0", "") if i is not None and i < len(fila) and fila[i] else "")  # noqa: E731
        nombre = get(i_nombre)
        if not nombre:
            continue
        # El correo genérico del puesto sigue sirviendo cuando hay un reemplazo.
        correo = (get(i_generico) or get(i_utalca)).lower()
        if not _CORREO.match(correo):
            res.errores.append(f"Fila {n} ({nombre}): correo no válido.")
            continue
        tipos, sin = tipos_de_texto(get(i_tipo))
        if sin:
            res.sin_tipo.append(f"{nombre}: {', '.join(sin)}")
        for tipo in sorted(tipos):
            existente = db.scalars(
                select(AlertaDestinatario).where(AlertaDestinatario.tipo == tipo, AlertaDestinatario.correo == correo)
            ).first()
            if existente is not None:
                existente.nombre, existente.activo, existente.actualizado_por = nombre[:120], True, actor
                existente.ambito = get(i_prog)[:200] or existente.ambito
                res.actualizados += 1
            else:
                db.add(AlertaDestinatario(
                    tipo=tipo, nombre=nombre[:120], correo=correo, ambito=get(i_prog)[:200] or None,
                    activo=True, actualizado_por=actor,
                ))
                res.creados += 1
    db.flush()
    return res
