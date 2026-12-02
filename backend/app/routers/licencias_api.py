"""Router de Licencias — CEPA-121 CA-4.

Expone historial de licencias y días acumulados por folio.
Reutiliza calcular_acumulado de EPIC-07 (app.services.licencias_acumulado).
calcular_acumulado recibe ingreso_id (no folio), devuelve ResultadoAcumulado
con campo dias_acumulados_vigentes.
"""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import false, func, select
from sqlalchemy.orm import Session

from app.auth.deps import require_role
from app.db.session import get_db
from app.domain.enums_licencia import EstadoEnvioISL, TipoReposo
from app.models.ingreso import Ingreso
from app.models.licencia import LicenciaMedica
from app.models.paciente import Paciente
from app.schemas.licencia_api import (
    LicenciaListadoItem,
    LicenciaRead,
    LicenciasListado,
    LicenciasResponse,
)

router = APIRouter(prefix="/api/v1/licencias", tags=["licencias"])

_reader = require_role("Administrativo", "Coordinacion", "Auditor")


LIMITE_LISTADO = 500


@router.get("", response_model=LicenciasListado, dependencies=[Depends(_reader)])
def listar_licencias(
    tipo_lm: str | None = Query(None, description="Tipo de licencia (1, 5, 6…)"),
    tipo_reposo: TipoReposo | None = Query(None),
    envio_isl: EstadoEnvioISL | None = Query(None),
    vigentes: bool = Query(False, description="Solo las que cubren el día de hoy"),
    db: Session = Depends(get_db),
) -> LicenciasListado:
    """Q-019: licencias de todos los pacientes que cumplen los filtros, sin tener que
    buscar un paciente primero. Excluye las anuladas; las más recientes primero."""
    cond = [LicenciaMedica.anulada == false()]
    if tipo_lm:
        cond.append(LicenciaMedica.tipo_lm == tipo_lm)
    if tipo_reposo is not None:
        cond.append(LicenciaMedica.tipo_reposo == tipo_reposo.value)
    if envio_isl is not None:
        cond.append(LicenciaMedica.envio_isl == envio_isl.value)
    if vigentes:
        hoy = date.today()
        cond += [LicenciaMedica.fecha_inicio <= hoy, LicenciaMedica.fecha_termino >= hoy]
    base = (
        select(LicenciaMedica, Ingreso, Paciente)
        .join(Ingreso, LicenciaMedica.ingreso_id == Ingreso.id)
        .join(Paciente, Ingreso.paciente_id == Paciente.id)
        .where(*cond)
    )
    total = db.execute(select(func.count()).select_from(base.subquery())).scalar_one()
    filas = db.execute(
        base.order_by(LicenciaMedica.fecha_inicio.desc(), LicenciaMedica.id.desc()).limit(LIMITE_LISTADO)
    ).all()
    items = [
        LicenciaListadoItem(
            **LicenciaRead.model_validate(lm).model_dump(),
            paciente_id=pac.id,
            paciente_nombre=pac.nombre,
            paciente_rut=pac.rut,
            folio=ing.folio,
        )
        for lm, ing, pac in filas
    ]
    return LicenciasListado(total=total, limite=LIMITE_LISTADO, items=items)


@router.get(
    "/folio/{folio}",
    response_model=LicenciasResponse,
    dependencies=[Depends(_reader)],
)
def obtener_licencias(folio: str, db: Session = Depends(get_db)) -> LicenciasResponse:
    """CA-4: historial de licencias y días acumulados del folio.

    Usa calcular_acumulado de EPIC-07 con ingreso_id. Si el folio no existe → 404.
    """
    from app.services.folio import ingreso_vigente_por_folio

    # Un folio puede repetirse entre ingresos del mismo paciente: se informa el vigente.
    ingreso = ingreso_vigente_por_folio(db, folio)
    if ingreso is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe ingreso con folio {folio!r}",
        )

    from app.services.licencias_acumulado import calcular_acumulado

    licencias = list(
        db.scalars(
            select(LicenciaMedica)
            .where(LicenciaMedica.ingreso_id == ingreso.id)
            # Mismo orden que la ficha (por ingreso): sin orden, Oracle devuelve las filas
            # en cualquier orden y una licencia recién creada podía quedar perdida en medio.
            .order_by(LicenciaMedica.fecha_inicio, LicenciaMedica.id)
        ).all()
    )
    # calcular_acumulado toma ingreso_id y devuelve ResultadoAcumulado
    resultado = calcular_acumulado(db, ingreso.id)
    return LicenciasResponse(
        folio=folio,
        ingreso_id=ingreso.id,
        historial=[LicenciaRead.model_validate(lic) for lic in licencias],
        dias_acumulados=resultado.dias_acumulados_vigentes,
    )
