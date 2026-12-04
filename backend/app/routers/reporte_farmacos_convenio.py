"""Reporte «Externalizado» de fármacos (QA-010 / QA-013): cada fármaco recetado en el período,
clasificado frente a la canasta del Convenio 002 y la lista Externalizado
(``app.services.reporte_farmacos_convenio``). Lectores: Coordinación y Administrativo.
"""

from __future__ import annotations

from collections import Counter

from fastapi.concurrency import run_in_threadpool
from fastapi import APIRouter, Depends, HTTPException, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.audit.service import record_audit
from app.auth.deps import require_role
from app.db.session import get_db
from app.routers.reporte_ambulatorio import Desde, Hasta, _excel, _validar_rango
from app.schemas.reportes_ambulatorio_externalizado import (
    FarmacoConvenioItem,
    RetirosCargaResumen,
    RetirosMes,
    ReporteFarmacosConvenioResponse,
    ResumenClasificacion,
)
from app.services import reporte_farmacos_convenio, retiros_externalizado

router = APIRouter(prefix="/api/v1/reportes", tags=["reportes"])

_lector_farmacos = require_role("Coordinacion", "Administrativo")

_CLASIFICACIONES = ("Convenio 002", "Convenio 001", "REVISAR", "Fuera de convenio")


@router.get("/farmacos-convenio", response_model=ReporteFarmacosConvenioResponse)
def get_farmacos_convenio(
    fecha_desde: Desde,
    fecha_hasta: Hasta,
    paciente_id: int | None = Query(None, description="Solo los fármacos de este paciente"),
    incluir_esquema: bool = Query(
        False, description="COR-07: incluir los fármacos de esquema (Pilar 04-12: por defecto no cuentan)"
    ),
    db: Session = Depends(get_db),
    current_user=Depends(_lector_farmacos),
) -> ReporteFarmacosConvenioResponse:
    _validar_rango(fecha_desde, fecha_hasta)
    filas = reporte_farmacos_convenio.construir_filas(
        db, fecha_desde, fecha_hasta, paciente_id=paciente_id, incluir_esquema=incluir_esquema
    )
    conteo = Counter(f.clasificacion for f in filas)
    record_audit(
        db, actor=current_user.username, action="CREATE", entity="reporte_farmacos_convenio",
        entity_id=f"{fecha_desde}/{fecha_hasta}",
    )
    db.commit()
    return ReporteFarmacosConvenioResponse(
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        total=len(filas),
        resumen=[ResumenClasificacion(clasificacion=c, total=conteo.get(c, 0)) for c in _CLASIFICACIONES],
        items=[FarmacoConvenioItem(**vars(f)) for f in filas],
    )


@router.get("/farmacos-convenio/excel")
def get_farmacos_convenio_excel(
    fecha_desde: Desde,
    fecha_hasta: Hasta,
    paciente_id: int | None = Query(None),
    incluir_esquema: bool = Query(False),
    db: Session = Depends(get_db),
    current_user=Depends(_lector_farmacos),
) -> Response:
    _validar_rango(fecha_desde, fecha_hasta)
    filas = reporte_farmacos_convenio.construir_filas(
        db, fecha_desde, fecha_hasta, paciente_id=paciente_id, incluir_esquema=incluir_esquema
    )
    contenido = reporte_farmacos_convenio.generar_excel(filas)
    record_audit(
        db, actor=current_user.username, action="CREATE", entity="reporte_farmacos_convenio_excel",
        entity_id=f"{fecha_desde}/{fecha_hasta}",
    )
    db.commit()
    return _excel(
        contenido, f"externalizado-{fecha_desde.isoformat()}-{fecha_hasta.isoformat()}.xlsx"
    )


# ── QA-013: planilla mensual de retiros de Externalizado ─────────────────────

MAX_BYTES_PLANILLA = 10 * 1024 * 1024


@router.post("/farmacos-convenio/retiros", response_model=RetirosCargaResumen)
async def cargar_retiros(
    file: UploadFile,
    mes: str = Query(..., pattern=r"^\d{4}-(0[1-9]|1[0-2])$", description="Mes de la planilla, AAAA-MM"),
    db: Session = Depends(get_db),
    current_user=Depends(_lector_farmacos),
) -> RetirosCargaResumen:
    """Sube la planilla de Externalizado del mes (xlsx o csv con RUT, paciente, medicamento,
    cantidad y fecha de retiro). Reemplaza la del mismo mes."""
    nombre = file.filename or ""
    if not nombre.lower().endswith((".xlsx", ".csv")):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "La planilla debe ser .xlsx o .csv.")
    contenido = await file.read(MAX_BYTES_PLANILLA + 1)
    if len(contenido) > MAX_BYTES_PLANILLA:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "La planilla supera el máximo de 10 MB.")
    try:
        # Parseo síncrono y potencialmente lento: fuera del event loop.
        lectura = await run_in_threadpool(retiros_externalizado.leer_planilla, contenido, nombre)
    except retiros_externalizado.PlanillaInvalida as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc
    if not lectura.filas:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "La planilla no trae filas válidas. " + " ".join(lectura.errores[:5]),
        )
    retiros_externalizado.guardar_mes(db, mes, lectura.filas, current_user.username)
    record_audit(
        db, actor=current_user.username, action="CREATE", entity="retiro_externalizado",
        entity_id=f"{mes}|filas={len(lectura.filas)}",
    )
    db.commit()
    return RetirosCargaResumen(
        mes=mes, archivo=nombre, filas_guardadas=len(lectura.filas), errores=lectura.errores[:50],
    )


@router.get("/farmacos-convenio/retiros", response_model=list[RetirosMes])
def listar_retiros(
    db: Session = Depends(get_db),
    _current_user=Depends(_lector_farmacos),
) -> list[RetirosMes]:
    """Meses con planilla de retiros cargada."""
    return [RetirosMes(mes=m, filas=n, cargado_en=c) for m, n, c in retiros_externalizado.meses_cargados(db)]
