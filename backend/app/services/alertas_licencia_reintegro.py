"""Alerta «Licencia sin reintegro» (QA-010a, documento QA del 25-11-2026).

Paciente en tratamiento (ingreso activo o en encuadre), sin reintegro (ni parcial ni total) y
con ``dias`` o más días de licencia acumulados en el ingreso (días calendario sin solapar, sin
anuladas: ``calcular_acumulado``). El umbral se edita en la configuración de alertas: 90 según
el documento del 25-11; el 23-11 se habló de 45.

- Una alerta por ingreso (caso_tipo «ingreso»): si se resuelve a mano no reaparece.
- Se resuelve sola en el job al pasar a reintegro parcial o total, o al cerrarse el ingreso.
"""

from datetime import date, datetime, time, timezone

from sqlalchemy import exists, false, func, or_, select
from sqlalchemy.orm import Session

from app.audit.service import record_audit
from app.domain.enums import EstadoCaso
from app.domain.enums_alertas import EstadoAlerta, TipoAlerta
from app.domain.reintegro_enums import EstadoReintegro
from app.models.alertas import AlertaNotif
from app.models.ingreso import Ingreso
from app.models.licencia import LicenciaMedica
from app.models.reintegro import CasoReintegro
from app.services.licencias_acumulado import calcular_acumulado

TIPO = TipoAlerta.LICENCIA_SIN_REINTEGRO.value
CASO_TIPO = "ingreso"
_ABIERTAS = (EstadoAlerta.PENDIENTE.value, EstadoAlerta.LEIDA.value)
_EN_TRATAMIENTO = (EstadoCaso.ACTIVO.value, EstadoCaso.ENCUADRE.value)


def _con_reintegro():
    return exists().where(
        CasoReintegro.ingreso_id == Ingreso.id,
        CasoReintegro.estado_reintegro.in_((EstadoReintegro.PARCIAL.value, EstadoReintegro.TOTAL.value)),
    )


def alertar_licencia_sin_reintegro(
    db: Session, hoy: date, ventanas: dict, actor: str
) -> tuple[int, int]:
    """Crea las alertas que faltan y resuelve las que dejaron de aplicar. Devuelve (creadas, resueltas)."""
    config = ventanas.get(TIPO, {})
    ahora = datetime.now(timezone.utc)

    obsoletas = db.scalars(
        select(AlertaNotif)
        .join(Ingreso, Ingreso.id == AlertaNotif.caso_id)
        .where(
            AlertaNotif.tipo == TIPO,
            AlertaNotif.caso_tipo == CASO_TIPO,
            AlertaNotif.estado.in_(_ABIERTAS),
            or_(Ingreso.estado.not_in(_EN_TRATAMIENTO), _con_reintegro()),
        )
    ).all()
    for alerta in obsoletas:
        alerta.estado = EstadoAlerta.RESUELTA.value
        alerta.resuelta_en = ahora
    resueltas = len(obsoletas)
    if resueltas:
        db.flush()
        record_audit(
            db, actor=actor, action="UPDATE", entity="alerta_notif",
            entity_id=f"licencia-sin-reintegro-resuelta:{resueltas}",
            valor_nuevo=EstadoAlerta.RESUELTA.value,
        )

    if not config.get("activo", True):
        return 0, resueltas
    umbral = int(config.get("dias", 90))

    ya_alertados = set(
        db.scalars(select(AlertaNotif.caso_id).where(AlertaNotif.tipo == TIPO, AlertaNotif.caso_tipo == CASO_TIPO))
    )
    # Prefiltro en SQL por la suma bruta (≥ los días sin solapar); el cálculo fino, después.
    candidatos = db.execute(
        select(Ingreso.id)
        .join(LicenciaMedica, LicenciaMedica.ingreso_id == Ingreso.id)
        .where(
            Ingreso.estado.in_(_EN_TRATAMIENTO),
            LicenciaMedica.anulada == false(),
            ~_con_reintegro(),
        )
        .group_by(Ingreso.id)
        .having(func.sum(LicenciaMedica.cantidad_dias) >= umbral)
        .order_by(Ingreso.id)
    ).scalars().all()

    from app.services.alertas import _resolver_usuario  # noqa: PLC0415 (evita ciclo de importación)

    creadas = 0
    for ingreso_id in candidatos:
        if ingreso_id in ya_alertados:
            continue
        if calcular_acumulado(db, ingreso_id).dias_acumulados_vigentes < umbral:
            continue
        db.add(
            AlertaNotif(
                tipo=TIPO,
                estado=EstadoAlerta.PENDIENTE.value,
                caso_id=ingreso_id,
                caso_tipo=CASO_TIPO,
                usuario_id=_resolver_usuario(ingreso_id, db),
                plazo_objetivo=datetime.combine(hoy, time.min, tzinfo=timezone.utc),
                ventana_dias=umbral,
                email_enviado=False,
            )
        )
        creadas += 1
    if creadas:
        db.flush()
        record_audit(
            db, actor=actor, action="CREATE", entity="alerta_notif",
            entity_id=f"licencia-sin-reintegro:{creadas}",
        )
    return creadas, resueltas
