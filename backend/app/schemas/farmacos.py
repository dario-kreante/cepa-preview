"""Schemas Pydantic v2 para EPIC-02 — Gestión de Fármacos.

Incluye validaciones de negocio:
- Estado farmacológico como Enum (CEPA-020 RN-3).
- Frecuencia de fármaco como Enum (CEPA-021 RN-1).
- Fechas de receta: revisión y envío no anteriores a emisión (CEPA-022 RN-5).
- Seguimiento: plan/detalle obligatorio cuando la bandera es True (CEPA-023 RN-1/RN-2).
"""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.domain.enums import EstadoFarmacologico, FrecuenciaFarmaco


# ── RegistroFarmacologico ─────────────────────────────────────────────────────

class RegistroFarmacologicoCreate(BaseModel):
    ingreso_id: int
    medico_tratante: str
    estado_farmacologico: EstadoFarmacologico
    antecedentes_previos: str | None = None
    tratamiento_previo: str | None = None


class RegistroFarmacologicoUpdate(BaseModel):
    medico_tratante: str | None = None
    estado_farmacologico: EstadoFarmacologico | None = None
    antecedentes_previos: str | None = None
    tratamiento_previo: str | None = None
    activo: bool | None = None


class RegistroFarmacologicoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ingreso_id: int
    medico_tratante: str
    estado_farmacologico: EstadoFarmacologico
    antecedentes_previos: str | None
    tratamiento_previo: str | None
    activo: bool
    created_at: datetime
    updated_at: datetime


# ── EsquemaIndicacion ─────────────────────────────────────────────────────────

class EsquemaIndicacionCreate(BaseModel):
    registro_id: int
    medicamento: str
    dosis: str
    frecuencia: FrecuenciaFarmaco
    extra_sistema: bool = False


class EsquemaIndicacionBody(BaseModel):
    """Schema para el body del endpoint /{ingreso_id}/esquema (sin registro_id)."""

    medicamento: str
    dosis: str
    frecuencia: FrecuenciaFarmaco
    extra_sistema: bool = False


class EsquemaIndicacionUpdate(BaseModel):
    """Q-020: corrección de una indicación (solo los campos enviados). Los textos no pueden
    quedar vacíos (en Oracle '' es NULL y la columna es obligatoria)."""

    medicamento: str | None = Field(None, min_length=1, max_length=200)
    dosis: str | None = Field(None, min_length=1, max_length=80)
    frecuencia: FrecuenciaFarmaco | None = None
    extra_sistema: bool | None = None
    vigente: bool | None = None

    @field_validator("medicamento", "dosis")
    @classmethod
    def _sin_blancos(cls, v: str | None) -> str | None:
        if v is not None and not v.strip():
            raise ValueError("no puede quedar vacío")
        return v.strip() if v is not None else v


class EsquemaIndicacionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    registro_id: int
    medicamento: str
    dosis: str
    frecuencia: FrecuenciaFarmaco
    extra_sistema: bool
    vigente: bool
    anulada: bool = False
    created_at: datetime


# ── Receta ────────────────────────────────────────────────────────────────────

class RecetaCreate(BaseModel):
    registro_id: int
    fecha_emision: date
    fecha_revision: date
    fecha_envio: date | None = None
    marca_medicamento: str

    @model_validator(mode="after")
    def _validar_orden_fechas(self) -> "RecetaCreate":
        if self.fecha_revision < self.fecha_emision:
            raise ValueError(
                "fecha_revision no puede ser anterior a fecha_emision (CEPA-022 RN-5)"
            )
        if self.fecha_envio is not None and self.fecha_envio < self.fecha_emision:
            raise ValueError(
                "fecha_envio no puede ser anterior a fecha_emision (CEPA-022 RN-5)"
            )
        return self


class RecetaBody(BaseModel):
    """Schema para el body del endpoint /{ingreso_id}/recetas (sin registro_id)."""

    fecha_emision: date
    fecha_revision: date
    fecha_envio: date | None = None
    marca_medicamento: str

    @model_validator(mode="after")
    def _validar_orden_fechas(self) -> "RecetaBody":
        if self.fecha_revision < self.fecha_emision:
            raise ValueError(
                "fecha_revision no puede ser anterior a fecha_emision (CEPA-022 RN-5)"
            )
        if self.fecha_envio is not None and self.fecha_envio < self.fecha_emision:
            raise ValueError(
                "fecha_envio no puede ser anterior a fecha_emision (CEPA-022 RN-5)"
            )
        return self


class RecetaRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    registro_id: int
    fecha_emision: date
    fecha_revision: date
    fecha_envio: date | None
    marca_medicamento: str
    created_at: datetime
    updated_at: datetime


# ── SeguimTratamiento ─────────────────────────────────────────────────────────

class SeguimTratamientoCreate(BaseModel):
    registro_id: int
    disminucion_farmacos: bool
    plan_disminucion: str | None = None
    cambio_esquema: bool
    detalle_cambio: str | None = None
    observaciones: str | None = None

    @model_validator(mode="after")
    def _validar_detalles_obligatorios(self) -> "SeguimTratamientoCreate":
        if self.disminucion_farmacos and not self.plan_disminucion:
            raise ValueError(
                "plan_disminucion es obligatorio cuando disminucion_farmacos=True (CEPA-023 RN-1)"
            )
        if self.cambio_esquema and not self.detalle_cambio:
            raise ValueError(
                "detalle_cambio es obligatorio cuando cambio_esquema=True (CEPA-023 RN-2)"
            )
        return self


class SeguimTratamientoBody(BaseModel):
    """Schema para el body del endpoint /{ingreso_id}/seguimiento (sin registro_id)."""

    disminucion_farmacos: bool
    plan_disminucion: str | None = None
    cambio_esquema: bool
    detalle_cambio: str | None = None
    observaciones: str | None = None

    @model_validator(mode="after")
    def _validar_detalles_obligatorios(self) -> "SeguimTratamientoBody":
        if self.disminucion_farmacos and not self.plan_disminucion:
            raise ValueError(
                "plan_disminucion es obligatorio cuando disminucion_farmacos=True (CEPA-023 RN-1)"
            )
        if self.cambio_esquema and not self.detalle_cambio:
            raise ValueError(
                "detalle_cambio es obligatorio cuando cambio_esquema=True (CEPA-023 RN-2)"
            )
        return self


class SeguimTratamientoUpdate(BaseModel):
    """Q-021: corrección de un seguimiento (solo los campos enviados). Los Sí/No no aceptan
    null: son obligatorios en la tabla."""

    disminucion_farmacos: bool | None = None
    plan_disminucion: str | None = None
    cambio_esquema: bool | None = None
    detalle_cambio: str | None = None
    observaciones: str | None = None

    @model_validator(mode="after")
    def _si_no_obligatorios(self) -> "SeguimTratamientoUpdate":
        for campo in ("disminucion_farmacos", "cambio_esquema"):
            if campo in self.model_fields_set and getattr(self, campo) is None:
                raise ValueError(f"{campo} no puede ser null")
        return self


class SeguimTratamientoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    registro_id: int
    disminucion_farmacos: bool
    plan_disminucion: str | None
    cambio_esquema: bool
    detalle_cambio: str | None
    observaciones: str | None
    anulado: bool = False
    created_at: datetime
    updated_at: datetime


# ── Alerta ────────────────────────────────────────────────────────────────────

class AlertaRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    receta_id: int
    tipo: str
    mensaje: str
    leida: bool
    created_at: datetime
