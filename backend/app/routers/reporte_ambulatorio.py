"""Reporte «Ambulatorio» (QA del 23-11-2026): atenciones realizadas en el formato de la
plataforma ISL, con región, comuna y sus códigos CUT (``app.services.reporte_ambulatorio``).

Lectores: los mismos de los reportes de ODA. También define los helpers de rango y descarga que
usa el reporte «Externalizado».
"""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.audit.service import record_audit
from app.auth.deps import require_role
from app.db.session import get_db
from app.schemas.reportes_ambulatorio_externalizado import (
    AmbulatorioItem,
    MontosAnio,
    MontosCargaResumen,
    ReporteAmbulatorioResponse,
)
from app.services import montos_prestacion, reporte_ambulatorio
from app.services.retiros_externalizado import PlanillaInvalida
from app.services.excel import XLSX

router = APIRouter(prefix="/api/v1/reportes", tags=["reportes"])

# Mismos lectores que los reportes de ODA.
_lector_ambulatorio = require_role("Coordinacion", "Auditor", "Administrativo")
# COR-06: la planilla anual de montos la sube Coordinación.
_carga_montos = require_role("Coordinacion")

Desde = Annotated[date, Query(description="Inicio del período (obligatorio)")]
Hasta = Annotated[date, Query(description="Fin del período, inclusive (obligatorio)")]


def _validar_rango(desde: date, hasta: date) -> None:
    if desde > hasta:
        raise HTTPException(
            422, "La fecha desde no puede ser posterior a la fecha hasta."
        )


def _excel(contenido: bytes, nombre: str) -> Response:
    return Response(
        content=contenido,
        media_type=XLSX,
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


# ── Ambulatorio ────────────────────────────────────────────────────────────────


@router.get("/ambulatorio", response_model=ReporteAmbulatorioResponse)
def get_ambulatorio(
    fecha_desde: Desde,
    fecha_hasta: Hasta,
    programa: str | None = Query(
        None, description="regular | ingreso_isl | tratamiento_isl | ley_karin | pipt (otro valor: coincidencia exacta)"
    ),
    region: str | None = Query(None, description="Región del paciente (lista de SIGE)"),
    db: Session = Depends(get_db),
    current_user=Depends(_lector_ambulatorio),
) -> ReporteAmbulatorioResponse:
    _validar_rango(fecha_desde, fecha_hasta)
    filas = reporte_ambulatorio.construir_filas(
        db, fecha_desde, fecha_hasta, programa=programa, region=region
    )
    record_audit(
        db, actor=current_user.username, action="CREATE", entity="reporte_ambulatorio",
        entity_id=f"{fecha_desde}/{fecha_hasta}",
    )
    db.commit()
    return ReporteAmbulatorioResponse(
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        total=len(filas),
        total_revisar=sum(1 for f in filas if f.revisar),
        items=[AmbulatorioItem(**vars(f)) for f in filas],
    )


@router.get("/ambulatorio/excel")
def get_ambulatorio_excel(
    fecha_desde: Desde,
    fecha_hasta: Hasta,
    programa: str | None = Query(None),
    region: str | None = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(_lector_ambulatorio),
) -> Response:
    _validar_rango(fecha_desde, fecha_hasta)
    filas = reporte_ambulatorio.construir_filas(
        db, fecha_desde, fecha_hasta, programa=programa, region=region
    )
    contenido = reporte_ambulatorio.generar_excel(filas)
    record_audit(
        db, actor=current_user.username, action="CREATE", entity="reporte_ambulatorio_excel",
        entity_id=f"{fecha_desde}/{fecha_hasta}",
    )
    db.commit()
    return _excel(contenido, f"ambulatorio-{fecha_desde.isoformat()}-{fecha_hasta.isoformat()}.xlsx")


# ── COR-06: planilla anual de montos de las prestaciones ──────────────────────

MAX_BYTES_MONTOS = 5 * 1024 * 1024


@router.post("/ambulatorio/montos", response_model=MontosCargaResumen)
async def cargar_montos(
    file: UploadFile,
    anio: int = Query(..., ge=2020, le=2100, description="Año de los montos"),
    db: Session = Depends(get_db),
    current_user=Depends(_carga_montos),
) -> MontosCargaResumen:
    """Sube la planilla de montos del año (xlsx o csv con código y/o glosa de la prestación y
    monto; opcionales año, IVA y monto total). Reemplaza la del mismo año."""
    nombre = file.filename or ""
    if not nombre.lower().endswith((".xlsx", ".csv")):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "La planilla debe ser .xlsx o .csv.")
    contenido = await file.read(MAX_BYTES_MONTOS + 1)
    if len(contenido) > MAX_BYTES_MONTOS:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "La planilla supera el máximo de 5 MB.")
    try:
        lectura = await run_in_threadpool(montos_prestacion.leer_planilla, contenido, nombre, anio)
    except PlanillaInvalida as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc
    if not lectura.filas:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "La planilla no trae montos válidos. " + " ".join(lectura.errores[:5]),
        )
    montos_prestacion.guardar_anio(db, anio, lectura.filas, current_user.username)
    record_audit(
        db, actor=current_user.username, action="CREATE", entity="monto_prestacion",
        entity_id=f"{anio}|filas={len(lectura.filas)}",
    )
    db.commit()
    return MontosCargaResumen(
        anio=anio, archivo=nombre, filas_guardadas=len(lectura.filas), errores=lectura.errores[:50],
    )


@router.get("/ambulatorio/montos", response_model=list[MontosAnio])
def listar_montos(
    db: Session = Depends(get_db),
    _current_user=Depends(_lector_ambulatorio),
) -> list[MontosAnio]:
    """Años con planilla de montos cargada."""
    return [MontosAnio(anio=a, filas=n, cargado_en=c) for a, n, c in montos_prestacion.anios_cargados(db)]
