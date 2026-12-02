from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.domain.enums import (
    MotivoCierre,
    EstadoCaso,
    Sexo,
    TipoAlta,
    TipoDerivacion,
    TipoIngreso,
)
from app.util.rut import RutInvalidoError, normalizar_rut


def _texto_o_none(v: str | None) -> str | None:
    """Texto en blanco = sin dato. Oracle guarda '' como NULL: así todas las BD quedan igual."""
    return (v.strip() or None) if v is not None else None


class IngresoCreate(BaseModel):
    """Alta de ingreso en formulario único (CEPA-010). Campos obligatorios = D6.

    DD-3 (EPIC-09 rework): se añaden como opcionales programa, tipo_convenio,
    profesional_id, especialidad y tipo_atencion para que el crear_ingreso los
    almacene en la tabla `ingreso` y los reportes puedan filtrar por ellos.
    """

    # Solo con `paciente_id` (completar un borrador de SALUTEM) el RUT puede faltar.
    paciente_id: int | None = None
    rut: str | None = None
    nombre: str
    sexo: Sexo
    edad: int
    region: str
    # Se conocen después de algunos controles: no se exigen al crear (QA-004, QA UTalca 29-10).
    diagnostico: str | None = None
    tipo_derivacion: TipoDerivacion
    tipo_ingreso: TipoIngreso
    modelo_tratamiento: str | None = None
    fecha_ingreso: date
    # opcionales — datos paciente
    comuna: str | None = None
    telefono: str | None = None
    correo: str | None = None
    fecha_diep_diat: date | None = None
    razon_social: str | None = None
    numero_siniestro: str | None = None
    # folio manual (CEPA-011)
    folio: str | None = None
    es_reingreso: bool = False
    # DD-3: dimensiones de reporte (opcionales)
    programa: str | None = None
    tipo_convenio: str | None = None
    profesional_id: int | None = None
    especialidad: str | None = None
    tipo_atencion: str | None = None

    _blanco_es_vacio = field_validator(
        "diagnostico", "modelo_tratamiento", "programa", "tipo_convenio"
    )(_texto_o_none)

    @field_validator("rut")
    @classmethod
    def _rut_valido(cls, v: str | None) -> str | None:
        if v is None:
            return None
        try:
            return normalizar_rut(v)
        except RutInvalidoError as exc:
            raise ValueError(f"RUT inválido: {v}") from exc

    @field_validator("edad")
    @classmethod
    def _edad_positiva(cls, v: int) -> int:
        if v <= 0 or v > 130:
            raise ValueError("edad fuera de rango")
        return v

    @model_validator(mode="after")
    def _rut_obligatorio_sin_paciente(self) -> "IngresoCreate":
        if self.rut is None and self.paciente_id is None:
            raise ValueError("El RUT es obligatorio")
        return self


class IngresoUpdate(BaseModel):
    """Edición de la ficha de ingreso (BUG-2608-01 / CEPA-010). Actualización parcial.

    RUT y folio no se editan: el RUT ancla la integración con SALUTEM y el folio
    tiene reglas propias (PA-v5-01). Enviarlos es un 422, no se ignoran en silencio.
    """

    model_config = ConfigDict(extra="forbid")

    # datos del paciente
    nombre: str | None = None
    sexo: Sexo | None = None
    edad: int | None = None
    region: str | None = None
    comuna: str | None = None
    telefono: str | None = None
    correo: str | None = None
    # datos del ingreso
    diagnostico: str | None = None
    tipo_derivacion: TipoDerivacion | None = None
    tipo_ingreso: TipoIngreso | None = None
    modelo_tratamiento: str | None = None
    fecha_ingreso: date | None = None
    fecha_diep_diat: date | None = None
    razon_social: str | None = None
    numero_siniestro: str | None = None
    # Programa del ingreso. Sin lista cerrada: un valor antiguo se conserva al editar.
    programa: str | None = None
    # Convenio: se valida contra el catálogo en el servicio; un valor antiguo se conserva al editar.
    tipo_convenio: str | None = None

    _blanco_es_vacio = field_validator(
        "diagnostico", "modelo_tratamiento", "programa", "tipo_convenio"
    )(_texto_o_none)

    @field_validator("edad")
    @classmethod
    def _edad_positiva(cls, v: int | None) -> int | None:
        if v is not None and (v <= 0 or v > 130):
            raise ValueError("edad fuera de rango")
        return v

    @model_validator(mode="after")
    def _obligatorios_no_se_vacian(self) -> "IngresoUpdate":
        obligatorios = (
            "nombre", "sexo", "edad", "region",
            "tipo_derivacion", "tipo_ingreso", "fecha_ingreso",
        )
        vaciados = [c for c in obligatorios if c in self.model_fields_set and getattr(self, c) is None]
        if vaciados:
            raise ValueError(f"Campos obligatorios no pueden quedar vacíos: {', '.join(vaciados)}")
        return self


class PacienteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rut: str | None
    nombre: str
    sexo: str | None
    edad: int | None
    region: str | None
    comuna: str | None
    telefono: str | None
    correo: str | None
    estado_registro: str
    origen: str


class IngresoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    paciente_id: int
    folio: str
    folio_manual: bool
    ingreso_anterior_id: int | None = None  # Q-018: folio que reemplazó (nueva DIEP)
    numero_siniestro: str | None
    fecha_ingreso: date
    fecha_diep_diat: date | None
    tipo_derivacion: TipoDerivacion
    tipo_ingreso: TipoIngreso
    modelo_tratamiento: str | None
    diagnostico: str | None
    razon_social: str | None
    programa: str | None = None
    tipo_convenio: str | None = None
    estado: EstadoCaso
    tipo_alta: TipoAlta | None
    fecha_alta: date | None
    flag_revision: bool
    observaciones: str | None
    tratamiento_iniciado: bool
    motivo_cierre: MotivoCierre | None = None
    fecha_cierre: datetime | None = None
    cierre_usuario: str | None = None


class IngresoCierre(BaseModel):
    """Cierre/alta del caso (CEPA-014). Solo se permite estado cerrado o derivado."""

    estado: EstadoCaso
    motivo_cierre: MotivoCierre | None = None
    tipo_alta: TipoAlta | None = None
    fecha_alta: date | None = None
    flag_revision: bool | None = None
    observaciones: str | None = None

    @model_validator(mode="after")
    def _motivo_obligatorio_al_cerrar(self) -> "IngresoCierre":
        if self.estado == EstadoCaso.CERRADO and self.motivo_cierre is None:
            raise ValueError("Debe indicar el motivo de cierre.")
        if self.estado != EstadoCaso.CERRADO and self.motivo_cierre is not None:
            raise ValueError("El motivo de cierre solo aplica al cerrar el caso.")
        return self

    @field_validator("estado")
    @classmethod
    def _solo_cierre_o_derivacion(cls, v: EstadoCaso) -> EstadoCaso:
        if v not in (EstadoCaso.CERRADO, EstadoCaso.DERIVADO):
            raise ValueError("El cierre solo admite estado 'cerrado' o 'derivado'.")
        return v


class HistorialCierreRead(BaseModel):
    """Un cierre del caso y, si se reabrió, cuándo, quién y por qué (QA-007)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    motivo_cierre: MotivoCierre
    fecha_cierre: date
    cerrado_por: str
    cerrado_en: datetime
    reabierto_por: str | None = None
    reabierto_en: datetime | None = None
    motivo_reapertura: str | None = None


class FolioUpdate(BaseModel):
    """Corrección del folio de un ingreso (solo Administrativo)."""

    folio: str = Field(min_length=1, max_length=30)

    @field_validator("folio")
    @classmethod
    def _sin_espacios(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("El folio no puede quedar vacío.")
        return v


class NuevoFolioCreate(BaseModel):
    """Q-018 (QA 25-11): nueva DIEP del mismo paciente → ingreso nuevo con otro folio.

    El ingreso actual se cierra («Nueva DIEP») con todos sus registros; el nuevo copia los
    datos del caso (programa, tipo de ingreso, modelo, convenio, razón social).
    """

    folio: str | None = Field(None, max_length=30, description="Vacío = folio automático")
    fecha_ingreso: date
    tipo_derivacion: TipoDerivacion = TipoDerivacion.DIEP
    fecha_diep_diat: date | None = None
    numero_siniestro: str | None = Field(None, max_length=40)
