"""Router EPIC-03: casos EPT, contactos, proceso y plazos.

Prefijo: /api/v1/casos-ept
RBAC:
  - escritura: solo Administrativo (D1).
  - lectura: Administrativo, Coordinacion, Auditor.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit.service import record_audit
from app.auth.deps import get_current_user, require_role
from app.db.session import get_db
from app.models.ept import PlazoEpt, ProcesoEpt
from app.domain.enums_ept import EstadoEpt
from app.schemas.ept import (
    EntrevistasEpetista,
    EntrevistasMesRead,
    CasoEptCreate,
    CasoEptRead,
    CasoEptResumenRead,
    CasoEptUpdate,
    ContactoEptCreate,
    ContactoEptPayload,
    ContactoEptRead,
    PlazoEptCreate,
    PlazoEptRead,
    PlazoEptUpdate,
    PlazosSugeridosRead,
    ProcesoEptCreate,
    ProcesoEptRead,
    ProcesoEptUpdate,
)
from app.services.ept import (
    actualizar_caso_ept,
    actualizar_plazo_ept,
    actualizar_proceso_ept,
    agregar_contacto_ept,
    listar_contactos_ept,
    obtener_contacto_ept_o_404,
    listar_casos_ept,
    crear_caso_ept,
    crear_plazo_ept,
    crear_proceso_ept,
    eliminar_caso_ept,
    listar_casos_ept_por_paciente,
    obtener_caso_ept_o_404,
    plazos_sugeridos,
)
from app.services.alertas import sincronizar_alertas_caso_ept

router = APIRouter(prefix="/api/v1/casos-ept", tags=["casos-ept"])

_writer = require_role("Administrativo")
_reader = require_role("Administrativo", "Coordinacion", "Auditor")


# ──────────────────────────────
# CasoEpt
# ──────────────────────────────

@router.post(
    "",
    response_model=CasoEptRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(_writer)],
)
def crear(
    payload: CasoEptCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> CasoEptRead:
    caso = crear_caso_ept(db, payload)
    record_audit(
        db,
        actor=current_user.username,
        action="CREATE",
        entity="caso_ept",
        entity_id=str(caso.id),
    )
    # QA-009: las alertas del caso se generan al guardar, sin esperar al job diario.
    sincronizar_alertas_caso_ept(db, caso.id, actor=current_user.username)
    db.commit()
    db.refresh(caso)
    return caso


@router.get(
    "",
    response_model=list[CasoEptResumenRead],
    dependencies=[Depends(_reader)],
)
def listar(
    paciente_id: int | None = Query(None, description="Paciente cuyos casos EPT se listan"),
    estado: EstadoEpt | None = Query(None, description="Sin paciente: filtra por estado (Q-023c)"),
    db: Session = Depends(get_db),
) -> list[CasoEptResumenRead]:
    """Casos EPT de todos los ingresos del paciente, con folio y plazos (QA-009). Sin
    paciente, los de todos los pacientes; con ``estado=abierto``, los activos (Q-023c)."""
    if paciente_id is not None:
        return listar_casos_ept_por_paciente(db, paciente_id)
    return listar_casos_ept(db, estado=estado.value if estado else None)


@router.get(
    "/entrevistas-mes",
    response_model=EntrevistasMesRead,
    dependencies=[Depends(_reader)],
)
def entrevistas_del_mes(
    mes: str = Query(..., pattern=r"^\d{4}-(0[1-9]|1[0-2])$", description="AAAA-MM"),
    db: Session = Depends(get_db),
) -> EntrevistasMesRead:
    """Q-023d: casos con entrevistas en el mes y el total de entrevistas por epetista."""
    anio, m = (int(x) for x in mes.split("-"))
    casos = listar_casos_ept(db, mes=(anio, m))
    totales: dict[str, list[int]] = {}
    for c in casos:
        par = totales.setdefault(c["eista"], [0, 0])
        par[0] += 1
        par[1] += c["entrevistas_mes"]
    por_epetista = [
        EntrevistasEpetista(eista=e, casos=n, entrevistas=t)
        for e, (n, t) in sorted(totales.items(), key=lambda kv: (-kv[1][1], kv[0]))
    ]
    return EntrevistasMesRead(mes=mes, casos=casos, por_epetista=por_epetista)


@router.get(
    "/{caso_id}",
    response_model=CasoEptRead,
    dependencies=[Depends(_reader)],
)
def obtener(caso_id: int, db: Session = Depends(get_db)) -> CasoEptRead:
    return obtener_caso_ept_o_404(db, caso_id)


@router.patch(
    "/{caso_id}",
    response_model=CasoEptRead,
    dependencies=[Depends(_writer)],
)
def actualizar(
    caso_id: int,
    payload: CasoEptUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> CasoEptRead:
    caso = obtener_caso_ept_o_404(db, caso_id)
    caso = actualizar_caso_ept(db, caso, payload)
    record_audit(
        db,
        actor=current_user.username,
        action="UPDATE",
        entity="caso_ept",
        entity_id=str(caso.id),
    )
    # QA-009: las alertas del caso se generan al guardar, sin esperar al job diario.
    sincronizar_alertas_caso_ept(db, caso.id, actor=current_user.username)
    db.commit()
    db.refresh(caso)
    return caso


@router.delete(
    "/{caso_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(_writer)],
)
def eliminar(
    caso_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> None:
    """Elimina un caso EPT creado por error (p. ej. duplicado). Queda en la auditoría."""
    caso = obtener_caso_ept_o_404(db, caso_id)
    resumen = (
        f"ingreso_id={caso.ingreso_id}; trabajador={caso.nombre_trabajador}; "
        f"fecha_ingreso_ept={caso.fecha_ingreso_ept}; estado={caso.estado}"
    )
    eliminar_caso_ept(db, caso)
    record_audit(
        db,
        actor=current_user.username,
        action="DELETE",
        entity="caso_ept",
        entity_id=str(caso_id),
        valor_anterior=resumen,
    )
    db.commit()


# ──────────────────────────────
# Contactos EPT
# ──────────────────────────────

@router.post(
    "/{caso_id}/contactos",
    response_model=ContactoEptRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(_writer)],
)
def agregar_contacto(
    caso_id: int,
    payload: ContactoEptPayload,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> ContactoEptRead:
    obtener_caso_ept_o_404(db, caso_id)
    # forzar caso_ept_id desde la URL (no del payload)
    data = ContactoEptCreate(caso_ept_id=caso_id, correo=payload.correo)
    contacto = agregar_contacto_ept(db, data)
    record_audit(
        db,
        actor=current_user.username,
        action="CREATE",
        entity="contacto_ept",
        entity_id=str(contacto.id),
    )
    db.commit()
    db.refresh(contacto)
    return contacto


@router.get(
    "/{caso_id}/contactos",
    response_model=list[ContactoEptRead],
    dependencies=[Depends(_reader)],
)
def listar_contactos(caso_id: int, db: Session = Depends(get_db)) -> list[ContactoEptRead]:
    """Q-023b: los contactos guardados se ven al volver a abrir la EPT."""
    obtener_caso_ept_o_404(db, caso_id)
    return listar_contactos_ept(db, caso_id)


@router.put(
    "/{caso_id}/contactos/{contacto_id}",
    response_model=ContactoEptRead,
    dependencies=[Depends(_writer)],
)
def editar_contacto(
    caso_id: int,
    contacto_id: int,
    payload: ContactoEptPayload,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> ContactoEptRead:
    contacto = obtener_contacto_ept_o_404(db, caso_id, contacto_id)
    anterior = contacto.correo
    contacto.correo = str(payload.correo)
    record_audit(
        db,
        actor=current_user.username,
        action="UPDATE",
        entity="contacto_ept",
        entity_id=str(contacto.id),
        valor_anterior=anterior,
        valor_nuevo=contacto.correo,
    )
    db.commit()
    db.refresh(contacto)
    return contacto


@router.delete(
    "/{caso_id}/contactos/{contacto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(_writer)],
)
def eliminar_contacto(
    caso_id: int,
    contacto_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> None:
    contacto = obtener_contacto_ept_o_404(db, caso_id, contacto_id)
    record_audit(
        db,
        actor=current_user.username,
        action="DELETE",
        entity="contacto_ept",
        entity_id=str(contacto.id),
        valor_anterior=contacto.correo,
    )
    db.delete(contacto)
    db.commit()


# ──────────────────────────────
# Proceso EPT
# ──────────────────────────────

@router.post(
    "/{caso_id}/proceso",
    response_model=ProcesoEptRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(_writer)],
)
def crear_proceso(
    caso_id: int,
    payload: ProcesoEptCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> ProcesoEptRead:
    caso = obtener_caso_ept_o_404(db, caso_id)
    proceso = crear_proceso_ept(db, payload, caso)
    record_audit(
        db,
        actor=current_user.username,
        action="CREATE",
        entity="proceso_ept",
        entity_id=str(proceso.id),
    )
    # QA-009: las alertas del caso se generan al guardar, sin esperar al job diario.
    sincronizar_alertas_caso_ept(db, caso.id, actor=current_user.username)
    db.commit()
    db.refresh(proceso)
    return proceso


@router.get(
    "/{caso_id}/proceso",
    response_model=ProcesoEptRead,
    dependencies=[Depends(_reader)],
)
def obtener_proceso(caso_id: int, db: Session = Depends(get_db)) -> ProcesoEptRead:
    proceso = db.execute(
        select(ProcesoEpt).where(ProcesoEpt.caso_ept_id == caso_id)
    ).scalar_one_or_none()
    if proceso is None:
        raise HTTPException(status_code=404, detail="Proceso EPT no encontrado.")
    return proceso


@router.patch(
    "/{caso_id}/proceso",
    response_model=ProcesoEptRead,
    dependencies=[Depends(_writer)],
)
def actualizar_proceso(
    caso_id: int,
    payload: ProcesoEptUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> ProcesoEptRead:
    caso = obtener_caso_ept_o_404(db, caso_id)
    proceso = db.execute(
        select(ProcesoEpt).where(ProcesoEpt.caso_ept_id == caso_id)
    ).scalar_one_or_none()
    if proceso is None:
        raise HTTPException(status_code=404, detail="Proceso EPT no encontrado.")
    proceso = actualizar_proceso_ept(db, proceso, payload, caso)
    record_audit(
        db,
        actor=current_user.username,
        action="UPDATE",
        entity="proceso_ept",
        entity_id=str(proceso.id),
    )
    # QA-009: las alertas del caso se generan al guardar, sin esperar al job diario.
    sincronizar_alertas_caso_ept(db, caso.id, actor=current_user.username)
    db.commit()
    db.refresh(proceso)
    return proceso


# ──────────────────────────────
# Plazos EPT
# ──────────────────────────────

@router.post(
    "/{caso_id}/plazos",
    response_model=PlazoEptRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(_writer)],
)
def crear_plazos(
    caso_id: int,
    payload: PlazoEptCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> PlazoEptRead:
    caso = obtener_caso_ept_o_404(db, caso_id)
    plazo = crear_plazo_ept(db, payload, caso)
    record_audit(
        db,
        actor=current_user.username,
        action="CREATE",
        entity="plazo_ept",
        entity_id=str(plazo.id),
    )
    # QA-009: las alertas del caso se generan al guardar, sin esperar al job diario.
    sincronizar_alertas_caso_ept(db, caso.id, actor=current_user.username)
    db.commit()
    db.refresh(plazo)
    return plazo


@router.get(
    "/{caso_id}/plazos",
    response_model=PlazoEptRead,
    dependencies=[Depends(_reader)],
)
def obtener_plazos(caso_id: int, db: Session = Depends(get_db)) -> PlazoEptRead:
    plazo = db.execute(
        select(PlazoEpt).where(PlazoEpt.caso_ept_id == caso_id)
    ).scalar_one_or_none()
    if plazo is None:
        raise HTTPException(status_code=404, detail="Plazos EPT no encontrados.")
    return plazo


@router.get(
    "/{caso_id}/plazos-sugeridos",
    response_model=PlazosSugeridosRead,
    dependencies=[Depends(_reader)],
)
def obtener_plazos_sugeridos(caso_id: int, db: Session = Depends(get_db)) -> PlazosSugeridosRead:
    """Plazos que el sistema propone (QA-009): ingreso + 15 y + 19 días corridos, adelantados
    al día hábil anterior si caen en fin de semana o feriado."""
    caso = obtener_caso_ept_o_404(db, caso_id)
    informe, isl = plazos_sugeridos(db, caso)
    return PlazosSugeridosRead(plazo_informe_ept=informe, plazo_portal_isl=isl)


@router.patch(
    "/{caso_id}/plazos",
    response_model=PlazoEptRead,
    dependencies=[Depends(_writer)],
)
def actualizar_plazos(
    caso_id: int,
    payload: PlazoEptUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> PlazoEptRead:
    caso = obtener_caso_ept_o_404(db, caso_id)
    plazo = db.execute(
        select(PlazoEpt).where(PlazoEpt.caso_ept_id == caso_id)
    ).scalar_one_or_none()
    if plazo is None:
        raise HTTPException(status_code=404, detail="Plazos EPT no encontrados.")
    plazo = actualizar_plazo_ept(db, plazo, payload, caso)
    record_audit(
        db,
        actor=current_user.username,
        action="UPDATE",
        entity="plazo_ept",
        entity_id=str(plazo.id),
    )
    # QA-009: las alertas del caso se generan al guardar, sin esperar al job diario.
    sincronizar_alertas_caso_ept(db, caso.id, actor=current_user.username)
    db.commit()
    db.refresh(plazo)
    return plazo
