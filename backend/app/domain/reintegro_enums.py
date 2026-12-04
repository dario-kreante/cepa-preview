"""Listas cerradas del módulo de Seguimiento de Reintegro (EPIC-04).

TipoDerivacion ya existe en app.domain.enums (EPIC-01); aquí solo se definen
los enums específicos del reintegro.

TipoReca es el catálogo de calificación RECA fijado en Decisiones v5 D20. El
control médico (CEPA-062) lo usa también como `EstadoReca`.
"""

from datetime import date
from enum import Enum

from app.domain.enums import TipoAlta  # noqa: F401


class EstadoReintegro(str, Enum):
    """Estado del proceso de reintegro (CEPA-042 RN-1)."""

    PENDIENTE = "pendiente"
    PARCIAL = "parcial"
    TOTAL = "total"


class EstadoSolicitudReca(str, Enum):
    """Estado de la solicitud de RECA, derivado (QA-003, PRD v5 §7.4.2): no se guarda."""

    PENDIENTE = "pendiente"
    SOLICITADA = "solicitada"
    RECIBIDA = "recibida"


def estado_solicitud_reca(fecha_solicitud: "date | None", tiene_reca: bool) -> EstadoSolicitudReca:
    """«Recibida» si el caso tiene RECA; si no, «solicitada» con fecha de solicitud, o «pendiente»."""
    if tiene_reca:
        return EstadoSolicitudReca.RECIBIDA
    if fecha_solicitud is not None:
        return EstadoSolicitudReca.SOLICITADA
    return EstadoSolicitudReca.PENDIENTE


class TipoTrabajador(str, Enum):
    """Relación laboral del trabajador del caso de reintegro (QA-008)."""

    DEPENDIENTE = "dependiente"
    INDEPENDIENTE = "independiente"


class TipoReca(str, Enum):
    """Calificación de la RECA (Resolución de Calificación) — Decisiones v5 D20.

    El desarrollo de la sigla NPE está pendiente de confirmar con el CEPA.
    """

    EP = "EP"   # Enfermedad profesional
    EC = "EC"   # Enfermedad común
    AT = "AT"   # Accidente del trabajo
    AC = "AC"   # Accidente común
    NPE = "NPE"
    NO_APLICA = "no_aplica"


class TipoResolucionReca(str, Enum):
    """QA-004 (Pilar, 04-12-2026): tipo de RECA de Reintegro según «D. Datos de la Resolución».

    Se guarda el número (1–14). Reemplaza a ``TipoReca`` solo en Reintegro; el control médico
    sigue con ``TipoReca`` (``EstadoReca``). La migración 1650 pasa EP→3, EC→7, AT→1 y AC→6; NPE
    y «no_aplica» no tienen equivalente y se conservan como valores anteriores.
    """

    R1 = "1"
    R2 = "2"
    R3 = "3"
    R4 = "4"
    R5 = "5"
    R6 = "6"
    R7 = "7"
    R8 = "8"
    R9 = "9"
    R10 = "10"
    R11 = "11"
    R12 = "12"
    R13 = "13"
    R14 = "14"


RESOLUCION_RECA_TEXTO: dict[str, str] = {
    "1": "Accidente del Trabajo",
    "2": "Accidente de Trayecto",
    "3": "Enfermedad Profesional",
    "4": "Accidente ocurrido a causa o con ocasión del trabajo con Alta Inmediata",
    "5": "Enfermedad laboral con Alta Inmediata y/o sin Incapacidad Permanente",
    "6": "Accidente Común",
    "7": "Enfermedad Común",
    "8": "Siniestro de trabajador no protegido por la Ley 16.744",
    "9": "Accidente ocurrido en el trayecto con Alta Inmediata",
    "10": "Accidente de dirigente sindical en cometido gremial",
    "11": "Accidente debido a fuerza mayor extraña ajena al trabajo",
    "12": "No se detecta enfermedad",
    "13": "Derivación a otro organismo administrador",
    "14": "Incidente laboral sin lesión",
}

# Valores guardados antes de la 1650 que no tienen equivalente en la lista nueva.
_RECA_ANTERIOR_TEXTO = {"NPE": "NPE (anterior)", "no_aplica": "No aplica (anterior)"}


def texto_reca(valor: str | None) -> str | None:
    """Texto del tipo de RECA de Reintegro: «3 Enfermedad Profesional», o el valor anterior."""
    if valor is None:
        return None
    if valor in RESOLUCION_RECA_TEXTO:
        return f"{valor} {RESOLUCION_RECA_TEXTO[valor]}"
    return _RECA_ANTERIOR_TEXTO.get(valor, valor)


# TipoAlta is re-exported from app.domain.enums to avoid duplication.
# The import at the top of this module provides the re-export.
