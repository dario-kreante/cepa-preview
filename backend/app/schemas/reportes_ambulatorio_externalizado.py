"""Schemas de los reportes «Ambulatorio» y «Externalizado» (QA del 23-11-2026)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


class AmbulatorioItem(BaseModel):
    cita_id: int
    region: str | None
    codigo_region: str | None
    comuna: str | None
    codigo_comuna: str | None
    numero_cuenta: str | None
    opa: str | None
    oda: str | None
    rut: str | None
    nombre: str
    cantidad: int
    codigo_prestacion: str | None
    glosa_prestacion: str | None
    fecha: date
    hora: str | None
    monto_neto: int | None
    iva: int | None
    monto_total: int | None
    folio: str
    programa: str | None
    # «SALUTEM» (atención) o «EPT» (entrevista, informe o portal; QA-014).
    origen: str = "SALUTEM"
    revisar: bool = False
    # QA-014 (Pilar 04-12): epetista, N° de entrevistas y fechas, en las filas EPT.
    epetista: str | None = None
    num_entrevistas: int | None = None
    fechas_entrevista: str | None = None


class ReporteAmbulatorioResponse(BaseModel):
    fecha_desde: date
    fecha_hasta: date
    total: int
    # QA-015: filas con glosa fuera de la lista del Ambulatorio (se cuentan aparte).
    total_revisar: int = 0
    items: list[AmbulatorioItem]


ClasificacionFarmaco = Literal["Convenio 001", "Convenio 002", "Fuera de convenio", "REVISAR"]


class FarmacoConvenioItem(BaseModel):
    origen: Literal["Receta", "Esquema"]
    registro_id: int
    fecha: date
    paciente_id: int
    paciente_nombre: str
    paciente_rut: str | None
    folio: str
    ingreso_id: int
    programa: str | None
    farmaco: str
    dosis: str | None
    codigo_sap: str | None
    clasificacion: ClasificacionFarmaco
    detalle: str
    coincidencias: list[str]
    # QA-013: cruce con la planilla mensual de retiros (None = mes sin planilla cargada).
    retiro: Literal["Retirado", "No retirado", "Retiro parcial"] | None = None
    retiro_detalle: str | None = None


class ResumenClasificacion(BaseModel):
    clasificacion: ClasificacionFarmaco
    total: int


class ReporteFarmacosConvenioResponse(BaseModel):
    fecha_desde: date
    fecha_hasta: date
    total: int
    resumen: list[ResumenClasificacion]
    items: list[FarmacoConvenioItem]


class RetirosCargaResumen(BaseModel):
    """Respuesta de la carga de la planilla mensual de retiros (QA-013)."""

    mes: str
    archivo: str
    filas_guardadas: int
    errores: list[str]


class RetirosMes(BaseModel):
    mes: str
    filas: int
    cargado_en: datetime


class MontosCargaResumen(BaseModel):
    """Respuesta de la carga de la planilla anual de montos (COR-06)."""

    anio: int
    archivo: str
    filas_guardadas: int
    errores: list[str]


class MontosAnio(BaseModel):
    anio: int
    filas: int
    cargado_en: datetime
