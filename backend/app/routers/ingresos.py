from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit.service import record_audit
from app.auth.deps import get_current_user, require_role
from app.db.session import get_db
from app.models.ingreso import Ingreso
from app.models.plan_tratamiento import PlanTratamiento
from app.schemas.consentimiento import ConsentimientoRead, ConsentimientoUpdate
from app.schemas.ingreso import (
    FolioUpdate,
    IngresoCierre,
    IngresoCreate,
    IngresoRead,
    IngresoUpdate,
    NuevoFolioCreate,
)
from app.schemas.plan_tratamiento import PlanTratamientoRead, PlanTratamientoUpsert
from app.schemas.seguimiento import SeguimientoRead, SeguimientoUpdate, ValidacionPlazo
from app.services.cierre import cerrar_ingreso
from app.services.consentimiento import iniciar_tratamiento, upsert_consentimiento
from app.services.ingreso import actualizar_ingreso, corregir_folio, crear_ingreso, nuevo_folio
from app.services.seguimiento import upsert_seguimiento, validar_plazo

router = APIRouter(prefix="/api/v1/ingresos", tags=["ingresos"])

_writer = require_role("Administrativo", "Coordinacion")
_reader = require_role("Administrativo", "Coordinacion", "Auditor")
# El folio lo corrige solo la Administrativa: Coordinación y Auditor lo ven.
_folio = require_role("Administrativo")


@router.get("", response_model=list[IngresoRead], dependencies=[Depends(_reader)])
def listar_ingresos(db: Session = Depends(get_db)) -> list[Ingreso]:
    """Lista todos los ingresos (CA-2 CEPA-121 — consulta de estado)."""
    return list(db.scalars(select(Ingreso).order_by(Ingreso.id)).all())


@router.post(
    "",
    response_model=IngresoRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(_writer)],
)
def crear(
    payload: IngresoCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> IngresoRead:
    ingreso = crear_ingreso(db, payload, actor=current_user.username)
    record_audit(
        db, actor=current_user.username, action="CREATE", entity="ingreso", entity_id=str(ingreso.id)
    )
    db.commit()
    db.refresh(ingreso)
    return ingreso


@router.put(
    "/{ingreso_id}",
    response_model=IngresoRead,
    dependencies=[Depends(_writer)],
)
def editar(
    ingreso_id: int,
    payload: IngresoUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> IngresoRead:
    """Edita la ficha de ingreso salvo RUT y folio (BUG-2608-01)."""
    ingreso = actualizar_ingreso(db, ingreso_id, payload)
    record_audit(
        db, actor=current_user.username, action="UPDATE", entity="ingreso", entity_id=str(ingreso.id)
    )
    db.commit()
    db.refresh(ingreso)
    return ingreso


@router.put(
    "/{ingreso_id}/folio",
    response_model=IngresoRead,
    dependencies=[Depends(_folio)],
)
def cambiar_folio(
    ingreso_id: int,
    payload: FolioUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> IngresoRead:
    """Corrige el folio de un ingreso (y de sus reingresos, fichas e IMED con ese folio)."""
    ingreso = corregir_folio(db, ingreso_id, payload.folio, actor=current_user.username)
    db.commit()
    db.refresh(ingreso)
    return ingreso


@router.post(
    "/{ingreso_id}/nuevo-folio",
    response_model=IngresoRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(_writer)],
)
def crear_nuevo_folio(
    ingreso_id: int,
    payload: NuevoFolioCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> IngresoRead:
    """Q-018: nueva DIEP → cierra este folio («Nueva DIEP») y abre otro ingreso del mismo
    paciente. Los registros del folio anterior no se mueven ni se pierden."""
    nuevo = nuevo_folio(db, ingreso_id, payload, actor=current_user.username, rol=current_user.role)
    db.commit()
    db.refresh(nuevo)
    return nuevo


@router.put(
    "/{ingreso_id}/seguimiento",
    response_model=SeguimientoRead,
    dependencies=[Depends(_writer)],
)
def actualizar_seguimiento(
    ingreso_id: int,
    payload: SeguimientoUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> SeguimientoRead:
    seg = upsert_seguimiento(db, ingreso_id, payload)
    record_audit(
        db, actor=current_user.username, action="UPDATE", entity="seguimiento", entity_id=str(seg.id)
    )
    db.commit()
    db.refresh(seg)
    return seg


@router.get(
    "/{ingreso_id}/seguimiento/validacion-plazo",
    response_model=ValidacionPlazo,
    dependencies=[Depends(_reader)],
)
def validacion_plazo(ingreso_id: int, db: Session = Depends(get_db)) -> ValidacionPlazo:
    return validar_plazo(db, ingreso_id)


@router.post(
    "/{ingreso_id}/cierre",
    response_model=IngresoRead,
    dependencies=[Depends(_writer)],
)
def cerrar(
    ingreso_id: int,
    payload: IngresoCierre,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> IngresoRead:
    ingreso = cerrar_ingreso(
        db, ingreso_id, payload, actor=current_user.username, rol=current_user.role
    )
    record_audit(
        db, actor=current_user.username, action="UPDATE", entity="ingreso", entity_id=str(ingreso.id)
    )
    db.commit()
    db.refresh(ingreso)
    return ingreso


@router.put(
    "/{ingreso_id}/consentimiento",
    response_model=ConsentimientoRead,
    dependencies=[Depends(_writer)],
)
def actualizar_consentimiento(
    ingreso_id: int,
    payload: ConsentimientoUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> ConsentimientoRead:
    consent = upsert_consentimiento(db, ingreso_id, payload)
    record_audit(
        db, actor=current_user.username, action="UPDATE", entity="consentimiento", entity_id=str(consent.id)
    )
    db.commit()
    db.refresh(consent)
    return consent


@router.post(
    "/{ingreso_id}/iniciar-tratamiento",
    response_model=IngresoRead,
    dependencies=[Depends(_writer)],
)
def iniciar_tratamiento_endpoint(
    ingreso_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> IngresoRead:
    ingreso = iniciar_tratamiento(db, ingreso_id)
    record_audit(
        db, actor=current_user.username, action="UPDATE", entity="ingreso", entity_id=str(ingreso.id)
    )
    db.commit()
    db.refresh(ingreso)
    return ingreso


@router.put(
    "/{ingreso_id}/plan-tratamiento",
    response_model=PlanTratamientoRead,
    dependencies=[Depends(_writer)],
)
def upsert_plan_tratamiento(
    ingreso_id: int,
    payload: PlanTratamientoUpsert,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> PlanTratamiento:
    """DD-2: crea o actualiza el plan de tratamiento de un ingreso (upsert).

    Si no existe plan, crea uno. Si ya existe, actualiza sesiones_plan y aumentos_isl.
    Auditoría + commit.
    """
    ingreso = db.get(Ingreso, ingreso_id)
    if ingreso is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingreso no encontrado")

    plan = db.scalars(
        select(PlanTratamiento).where(PlanTratamiento.ingreso_id == ingreso_id)
    ).first()

    if plan is None:
        plan = PlanTratamiento(
            ingreso_id=ingreso_id,
            sesiones_plan=payload.sesiones_plan,
            aumentos_isl=payload.aumentos_isl,
        )
        db.add(plan)
        db.flush()
        accion = "CREATE"
    else:
        plan.sesiones_plan = payload.sesiones_plan
        plan.aumentos_isl = payload.aumentos_isl
        accion = "UPDATE"

    record_audit(
        db,
        actor=current_user.username,
        action=accion,
        entity="plan_tratamiento",
        entity_id=str(ingreso_id),
    )
    db.commit()
    db.refresh(plan)
    return plan
