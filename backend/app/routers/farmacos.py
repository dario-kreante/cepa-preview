"""Router de Gestión de Fármacos (EPIC-02).

Prefijo: /api/v1/registro-farmacologico
Sub-recursos: /esquema, /recetas, /seguimiento, /recetas/alertas/generar

IMPORTANTE: el endpoint POST /recetas/alertas/generar se registra ANTES de
/{ingreso_id}/* para evitar que FastAPI intente parsear "recetas" como entero.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit.service import record_audit
from app.auth.deps import get_current_user, require_role
from app.db.session import get_db
from app.models.farmacos import RegistroFarmacologico
from app.models.ingreso import Ingreso
from app.schemas.farmaco_sugerido import FarmacoSugeridoRead
from app.schemas.farmacos import (
    AlertaRead,
    EsquemaIndicacionBody,
    EsquemaIndicacionRead,
    EsquemaIndicacionUpdate,
    RecetaBody,
    RecetaRead,
    RegistroFarmacologicoCreate,
    RegistroFarmacologicoRead,
    RegistroFarmacologicoUpdate,
    SeguimTratamientoBody,
    SeguimTratamientoRead,
    SeguimTratamientoUpdate,
)
from app.services.farmacos import (
    agregar_indicacion,
    actualizar_registro,
    crear_o_reactivar_registro,
    crear_receta,
    crear_seguimiento,
    editar_indicacion,
    editar_seguimiento,
    generar_alertas_revision,
    listar_indicaciones,
    listar_recetas,
    listar_seguimientos,
    obtener_indicacion,
    obtener_registro_por_ingreso,
    obtener_seguimiento,
)
from app.services.farmacos_sugeridos import sugerir_farmacos

router = APIRouter(prefix="/api/v1/registro-farmacologico", tags=["farmacos"])

_writer = require_role("Administrativo", "Coordinacion")
_reader = require_role("Administrativo", "Coordinacion", "Auditor")


def _registro_para_listar(db: Session, ingreso_id: int) -> RegistroFarmacologico | None:
    """El registro del ingreso, o None si aún no se crea.

    Un ingreso recién creado no tiene registro farmacológico: sus listas (recetas,
    esquema, seguimiento) están vacías y eso no es un error. Solo un ingreso
    inexistente responde 404.
    """
    if db.get(Ingreso, ingreso_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe el ingreso {ingreso_id}.")
    return db.scalar(
        select(RegistroFarmacologico).where(RegistroFarmacologico.ingreso_id == ingreso_id)
    )


# ── RegistroFarmacologico (CEPA-020) ──────────────────────────────────────────

@router.post(
    "",
    response_model=RegistroFarmacologicoRead,
    dependencies=[Depends(_writer)],
)
def crear_registro(
    payload: RegistroFarmacologicoCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    registro, creado = crear_o_reactivar_registro(db, payload)
    record_audit(
        db,
        actor=current_user.username,
        action="CREATE" if creado else "UPDATE",
        entity="reg_farmacologico",
        entity_id=str(registro.id),
    )
    db.commit()
    db.refresh(registro)
    # HTTP 201 si nuevo, 200 si reactivado
    from fastapi.responses import JSONResponse
    from fastapi.encoders import jsonable_encoder

    if creado:
        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content=jsonable_encoder(RegistroFarmacologicoRead.model_validate(registro)),
        )
    return registro


# ── Alertas de revisión (CEPA-022 RN-3) ──────────────────────────────────────
# IMPORTANTE: este endpoint debe registrarse ANTES de /{ingreso_id}/* para que
# FastAPI no intente resolver "recetas" como un entero de ingreso_id.

@router.post(
    "/recetas/alertas/generar",
    response_model=list[AlertaRead],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(_writer)],
)
def generar_alertas_endpoint(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Ejecuta el proceso de alertas de revisión próxima (ventana 5 días)."""
    alertas = generar_alertas_revision(db)
    for alerta in alertas:
        record_audit(
            db,
            actor=current_user.username,
            action="CREATE",
            entity="alerta",
            entity_id=str(alerta.id),
        )
    db.commit()
    for alerta in alertas:
        db.refresh(alerta)
    return alertas


# ── RegistroFarmacologico read/update (CEPA-020) ──────────────────────────────

@router.get(
    "/{ingreso_id}",
    response_model=RegistroFarmacologicoRead,
    dependencies=[Depends(_reader)],
)
def obtener_registro(ingreso_id: int, db: Session = Depends(get_db)):
    return obtener_registro_por_ingreso(db, ingreso_id)


@router.patch(
    "/{ingreso_id}",
    response_model=RegistroFarmacologicoRead,
    dependencies=[Depends(_writer)],
)
def actualizar(
    ingreso_id: int,
    payload: RegistroFarmacologicoUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    registro = actualizar_registro(db, ingreso_id, payload)
    record_audit(
        db,
        actor=current_user.username,
        action="UPDATE",
        entity="reg_farmacologico",
        entity_id=str(registro.id),
    )
    db.commit()
    db.refresh(registro)
    return registro


# ── EsquemaIndicacion (CEPA-021) ──────────────────────────────────────────────

@router.post(
    "/{ingreso_id}/esquema",
    response_model=EsquemaIndicacionRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(_writer)],
)
def agregar_indicacion_endpoint(
    ingreso_id: int,
    payload: EsquemaIndicacionBody,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    registro = obtener_registro_por_ingreso(db, ingreso_id)
    from app.schemas.farmacos import EsquemaIndicacionCreate as _EIC

    data = _EIC(
        registro_id=registro.id,
        medicamento=payload.medicamento,
        dosis=payload.dosis,
        frecuencia=payload.frecuencia,
        extra_sistema=payload.extra_sistema,
    )
    indicacion = agregar_indicacion(db, data)
    record_audit(
        db,
        actor=current_user.username,
        action="CREATE",
        entity="esquema_indicacion",
        entity_id=str(indicacion.id),
    )
    db.commit()
    db.refresh(indicacion)
    return indicacion


@router.get(
    "/{ingreso_id}/esquema",
    response_model=list[EsquemaIndicacionRead],
    dependencies=[Depends(_reader)],
)
def listar_indicaciones_endpoint(ingreso_id: int, db: Session = Depends(get_db)):
    registro = _registro_para_listar(db, ingreso_id)
    return [] if registro is None else listar_indicaciones(db, registro.id)


# ── Receta (CEPA-022) ─────────────────────────────────────────────────────────

@router.post(
    "/{ingreso_id}/recetas",
    response_model=RecetaRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(_writer)],
)
def crear_receta_endpoint(
    ingreso_id: int,
    payload: RecetaBody,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    registro = obtener_registro_por_ingreso(db, ingreso_id)
    from app.schemas.farmacos import RecetaCreate as _RC

    data = _RC(
        registro_id=registro.id,
        fecha_emision=payload.fecha_emision,
        fecha_revision=payload.fecha_revision,
        fecha_envio=payload.fecha_envio,
        marca_medicamento=payload.marca_medicamento,
    )
    receta = crear_receta(db, data)
    record_audit(
        db,
        actor=current_user.username,
        action="CREATE",
        entity="receta",
        entity_id=str(receta.id),
    )
    db.commit()
    db.refresh(receta)
    return receta


@router.get(
    "/{ingreso_id}/sugeridos",
    response_model=list[FarmacoSugeridoRead],
    dependencies=[Depends(_reader)],
)
def farmacos_sugeridos_endpoint(ingreso_id: int, db: Session = Depends(get_db)):
    """Medicamentos leídos de las recetas de SALUTEM, para revisión humana. No escribe nada."""
    return sugerir_farmacos(db, ingreso_id)


@router.get(
    "/{ingreso_id}/recetas",
    response_model=list[RecetaRead],
    dependencies=[Depends(_reader)],
)
def listar_recetas_endpoint(ingreso_id: int, db: Session = Depends(get_db)):
    registro = _registro_para_listar(db, ingreso_id)
    return [] if registro is None else listar_recetas(db, registro.id)


# ── SeguimTratamiento (CEPA-023) ──────────────────────────────────────────────

@router.post(
    "/{ingreso_id}/seguimiento",
    response_model=SeguimTratamientoRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(_writer)],
)
def crear_seguimiento_endpoint(
    ingreso_id: int,
    payload: SeguimTratamientoBody,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    registro = obtener_registro_por_ingreso(db, ingreso_id)
    from app.schemas.farmacos import SeguimTratamientoCreate as _STC

    data = _STC(
        registro_id=registro.id,
        disminucion_farmacos=payload.disminucion_farmacos,
        plan_disminucion=payload.plan_disminucion,
        cambio_esquema=payload.cambio_esquema,
        detalle_cambio=payload.detalle_cambio,
        observaciones=payload.observaciones,
    )
    seguim = crear_seguimiento(db, data)
    record_audit(
        db,
        actor=current_user.username,
        action="CREATE",
        entity="seguim_tratamiento",
        entity_id=str(seguim.id),
    )
    db.commit()
    db.refresh(seguim)
    return seguim


@router.get(
    "/{ingreso_id}/seguimiento",
    response_model=list[SeguimTratamientoRead],
    dependencies=[Depends(_reader)],
)
def listar_seguimientos_endpoint(ingreso_id: int, db: Session = Depends(get_db)):
    registro = _registro_para_listar(db, ingreso_id)
    return [] if registro is None else listar_seguimientos(db, registro.id)


# ── Q-020 / Q-021 (QA 25-11): corregir o anular indicaciones y seguimientos ──


def _auditar(db, actor: str, accion: str, entidad: str, entidad_id: int, antes: str, despues: str) -> None:
    record_audit(db, actor=actor, action=accion, entity=entidad, entity_id=str(entidad_id),
                 valor_anterior=antes, valor_nuevo=despues)


def _resumen_ind(i) -> str:
    return f"{i.medicamento}|{i.dosis}|{i.frecuencia}|extra={i.extra_sistema}|vigente={i.vigente}|anulada={i.anulada}"


def _resumen_seg(g) -> str:
    return (f"disminucion={g.disminucion_farmacos}|plan={g.plan_disminucion}|cambio={g.cambio_esquema}"
            f"|detalle={g.detalle_cambio}|obs={g.observaciones}|anulado={g.anulado}")


@router.patch(
    "/{ingreso_id}/esquema/{indicacion_id}",
    response_model=EsquemaIndicacionRead,
    dependencies=[Depends(_writer)],
)
def editar_indicacion_endpoint(
    ingreso_id: int,
    indicacion_id: int,
    payload: EsquemaIndicacionUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    ind = obtener_indicacion(db, ingreso_id, indicacion_id)
    antes = _resumen_ind(ind)
    ind = editar_indicacion(db, ind, payload)
    _auditar(db, current_user.username, "UPDATE", "esquema_indicacion", ind.id, antes, _resumen_ind(ind))
    db.commit()
    db.refresh(ind)
    return ind


@router.post(
    "/{ingreso_id}/esquema/{indicacion_id}/anular",
    response_model=EsquemaIndicacionRead,
    dependencies=[Depends(_writer)],
)
def anular_indicacion_endpoint(
    ingreso_id: int,
    indicacion_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    ind = obtener_indicacion(db, ingreso_id, indicacion_id)
    antes = _resumen_ind(ind)
    ind.anulada = True
    ind.vigente = False
    _auditar(db, current_user.username, "ANULAR", "esquema_indicacion", ind.id, antes, _resumen_ind(ind))
    db.commit()
    db.refresh(ind)
    return ind


@router.patch(
    "/{ingreso_id}/seguimiento/{seguimiento_id}",
    response_model=SeguimTratamientoRead,
    dependencies=[Depends(_writer)],
)
def editar_seguimiento_endpoint(
    ingreso_id: int,
    seguimiento_id: int,
    payload: SeguimTratamientoUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    seg = obtener_seguimiento(db, ingreso_id, seguimiento_id)
    antes = _resumen_seg(seg)
    seg = editar_seguimiento(db, seg, payload)
    _auditar(db, current_user.username, "UPDATE", "seguim_tratamiento", seg.id, antes, _resumen_seg(seg))
    db.commit()
    db.refresh(seg)
    return seg


@router.post(
    "/{ingreso_id}/seguimiento/{seguimiento_id}/anular",
    response_model=SeguimTratamientoRead,
    dependencies=[Depends(_writer)],
)
def anular_seguimiento_endpoint(
    ingreso_id: int,
    seguimiento_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    seg = obtener_seguimiento(db, ingreso_id, seguimiento_id)
    antes = _resumen_seg(seg)
    seg.anulado = True
    _auditar(db, current_user.username, "ANULAR", "seguim_tratamiento", seg.id, antes, _resumen_seg(seg))
    db.commit()
    db.refresh(seg)
    return seg
