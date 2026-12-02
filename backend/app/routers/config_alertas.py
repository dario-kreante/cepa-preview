"""COMP-2609-07 — Configuración de alertas (umbrales por tipo) y calendario de festivos.

RBAC: Coordinación, Administrativo y Auditor leen; solo Coordinación escribe.
Toda escritura queda auditada (record_audit antes del único commit).
El job de alertas lee estos valores en cada ejecución: no hace falta reiniciar nada.
"""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit.service import record_audit
from app.auth.deps import require_role
from app.db.session import get_db
from app.models.config_alerta import AlertaDestinatario, ConfigAlerta, Festivo
from app.schemas.config_alertas import (
    ConfigAlertaItem,
    ConfigAlertaRead,
    DestinatarioBase,
    DestinatarioRead,
    FestivoCreate,
    ImportacionDestinatariosRead,
    FestivoRead,
)
from app.services.config_alertas import cargar_ventanas

router = APIRouter(prefix="/api/v1/config-alertas", tags=["config-alertas"])

_lector = require_role("Coordinacion", "Administrativo", "Auditor")
_escritor = require_role("Coordinacion")


def _leer_config(db: Session) -> list[ConfigAlertaRead]:
    ventanas = cargar_ventanas(db)
    autores = {c.tipo: c.actualizado_por for c in db.scalars(select(ConfigAlerta))}
    return [
        ConfigAlertaRead(tipo=tipo, actualizado_por=autores.get(tipo), **valores)
        for tipo, valores in ventanas.items()
    ]


@router.get("", response_model=list[ConfigAlertaRead])
def listar_config(
    db: Session = Depends(get_db), _usuario=Depends(_lector)
) -> list[ConfigAlertaRead]:
    """Los tipos de alerta con su ventana vigente (o el valor por defecto)."""
    return _leer_config(db)


@router.put("", response_model=list[ConfigAlertaRead])
def actualizar_config(
    payload: list[ConfigAlertaItem],
    db: Session = Depends(get_db),
    current_user=Depends(_escritor),
) -> list[ConfigAlertaRead]:
    """Actualiza (o crea) la configuración de los tipos enviados; el resto no cambia."""
    for item in payload:
        tipo = item.tipo.value
        fila = db.scalars(select(ConfigAlerta).where(ConfigAlerta.tipo == tipo)).one_or_none()
        nuevo = {"dias": item.dias, "habiles": item.habiles, "activo": item.activo}
        anterior = None
        if fila is None:
            fila = ConfigAlerta(tipo=tipo)
            db.add(fila)
        else:
            anterior = {"dias": fila.dias, "habiles": bool(fila.habiles), "activo": bool(fila.activo)}
            if anterior == nuevo:
                continue
        fila.dias, fila.habiles, fila.activo = item.dias, item.habiles, item.activo
        fila.actualizado_por = current_user.username
        db.flush()
        record_audit(
            db,
            actor=current_user.username,
            rol=current_user.role,
            action="UPDATE" if anterior is not None else "CREATE",
            entity="config_alerta",
            entity_id=tipo,
            valor_anterior=json.dumps(anterior) if anterior is not None else None,
            valor_nuevo=json.dumps(nuevo),
        )
    db.commit()
    return _leer_config(db)


@router.get("/festivos", response_model=list[FestivoRead])
def listar_festivos(db: Session = Depends(get_db), _usuario=Depends(_lector)) -> list[Festivo]:
    return list(db.scalars(select(Festivo).order_by(Festivo.fecha)))


@router.post("/festivos", response_model=FestivoRead, status_code=status.HTTP_201_CREATED)
def crear_festivo(
    payload: FestivoCreate,
    db: Session = Depends(get_db),
    current_user=Depends(_escritor),
) -> Festivo:
    existente = db.scalars(select(Festivo).where(Festivo.fecha == payload.fecha)).one_or_none()
    if existente is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe un festivo el {payload.fecha.isoformat()}",
        )
    festivo = Festivo(fecha=payload.fecha, descripcion=payload.descripcion.strip())
    db.add(festivo)
    db.flush()
    record_audit(
        db,
        actor=current_user.username,
        rol=current_user.role,
        action="CREATE",
        entity="festivo",
        entity_id=str(festivo.id),
        valor_nuevo=json.dumps({"fecha": payload.fecha.isoformat(), "descripcion": festivo.descripcion}),
    )
    db.commit()
    db.refresh(festivo)
    return festivo


@router.delete("/festivos/{festivo_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_festivo(
    festivo_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(_escritor),
) -> Response:
    festivo = db.get(Festivo, festivo_id)
    if festivo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Festivo no encontrado")
    anterior = json.dumps({"fecha": festivo.fecha.isoformat(), "descripcion": festivo.descripcion})
    db.delete(festivo)
    record_audit(
        db,
        actor=current_user.username,
        rol=current_user.role,
        action="DELETE",
        entity="festivo",
        entity_id=str(festivo_id),
        valor_anterior=anterior,
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ── COR-02: destinatarios de correo por tipo de alerta ───────────────────────

MAX_BYTES_PLANILLA = 2 * 1024 * 1024


def _destinatario_o_404(db: Session, destinatario_id: int) -> AlertaDestinatario:
    d = db.get(AlertaDestinatario, destinatario_id)
    if d is None:
        raise HTTPException(status_code=404, detail="Destinatario no encontrado.")
    return d


def _correo_repetido(db: Session, tipo: str, correo: str, excepto: int | None = None) -> None:
    q = select(AlertaDestinatario.id).where(AlertaDestinatario.tipo == tipo, AlertaDestinatario.correo == correo)
    if excepto is not None:
        q = q.where(AlertaDestinatario.id != excepto)
    if db.scalars(q).first() is not None:
        raise HTTPException(status_code=409, detail="Ese correo ya recibe este tipo de alerta.")


@router.get("/destinatarios", response_model=list[DestinatarioRead])
def listar_destinatarios(db: Session = Depends(get_db), _usuario=Depends(_lector)) -> list[DestinatarioRead]:
    return list(db.scalars(select(AlertaDestinatario).order_by(AlertaDestinatario.tipo, AlertaDestinatario.nombre)))


@router.post("/destinatarios", response_model=DestinatarioRead, status_code=status.HTTP_201_CREATED)
def crear_destinatario(
    payload: DestinatarioBase, db: Session = Depends(get_db), current_user=Depends(_escritor)
) -> DestinatarioRead:
    correo = str(payload.correo).lower()
    _correo_repetido(db, payload.tipo.value, correo)
    d = AlertaDestinatario(
        tipo=payload.tipo.value, nombre=payload.nombre.strip(), correo=correo, ambito=payload.ambito,
        activo=payload.activo, actualizado_por=current_user.username,
    )
    db.add(d)
    db.flush()
    record_audit(db, actor=current_user.username, action="CREATE", entity="alerta_destinatario",
                 entity_id=str(d.id), valor_nuevo=f"{d.tipo}|{d.correo}")
    db.commit()
    db.refresh(d)
    return d


@router.put("/destinatarios/{destinatario_id}", response_model=DestinatarioRead)
def editar_destinatario(
    destinatario_id: int, payload: DestinatarioBase, db: Session = Depends(get_db),
    current_user=Depends(_escritor),
) -> DestinatarioRead:
    """Cambia nombre, correo (p. ej. un reemplazo), tipo, ámbito o si está activo."""
    d = _destinatario_o_404(db, destinatario_id)
    correo = str(payload.correo).lower()
    _correo_repetido(db, payload.tipo.value, correo, excepto=d.id)
    anterior = f"{d.tipo}|{d.nombre}|{d.correo}|{d.activo}"
    d.tipo, d.nombre, d.correo = payload.tipo.value, payload.nombre.strip(), correo
    d.ambito, d.activo, d.actualizado_por = payload.ambito, payload.activo, current_user.username
    record_audit(db, actor=current_user.username, action="UPDATE", entity="alerta_destinatario",
                 entity_id=str(d.id), valor_anterior=anterior, valor_nuevo=f"{d.tipo}|{d.nombre}|{d.correo}|{d.activo}")
    db.commit()
    db.refresh(d)
    return d


@router.delete("/destinatarios/{destinatario_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_destinatario(
    destinatario_id: int, db: Session = Depends(get_db), current_user=Depends(_escritor)
) -> Response:
    d = _destinatario_o_404(db, destinatario_id)
    record_audit(db, actor=current_user.username, action="DELETE", entity="alerta_destinatario",
                 entity_id=str(d.id), valor_anterior=f"{d.tipo}|{d.correo}")
    db.delete(d)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/destinatarios/importar", response_model=ImportacionDestinatariosRead)
async def importar_destinatarios(
    file: UploadFile, db: Session = Depends(get_db), current_user=Depends(_escritor)
) -> ImportacionDestinatariosRead:
    """Carga la planilla «Equipo administrativo CEPA-SIGE»: crea o reactiva destinatarios."""
    from fastapi.concurrency import run_in_threadpool

    from app.services.alerta_destinatarios import importar_planilla

    if not (file.filename or "").lower().endswith(".xlsx"):
        raise HTTPException(status_code=415, detail="La planilla debe ser .xlsx.")
    contenido = await file.read(MAX_BYTES_PLANILLA + 1)
    if len(contenido) > MAX_BYTES_PLANILLA:
        raise HTTPException(status_code=413, detail="La planilla supera los 2 MB.")
    try:
        r = await run_in_threadpool(importar_planilla, db, contenido, current_user.username)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    record_audit(db, actor=current_user.username, action="CREATE", entity="alerta_destinatario",
                 entity_id=f"importacion:{r.creados}+{r.actualizados}")
    db.commit()
    return ImportacionDestinatariosRead(creados=r.creados, actualizados=r.actualizados,
                                        sin_tipo=r.sin_tipo, errores=r.errores)
