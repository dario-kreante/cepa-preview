"""Pacientes borrador: personas de SALUTEM que todavía no existen en el SIGE.

Corre al final de cada ciclo del sync, después de la vinculación. Cada persona sin paciente
(por RUT o por id de SALUTEM, en cualquier estado de registro) que fue creada en SALUTEM
desde la fecha de corte, que tiene una atención Atendida desde esa fecha o que tiene una
cita vigente (agendada, confirmada, recepcionada o atendida; no anulada ni inasistencia)
con fecha desde el corte, recibe un paciente `pendiente_folio` y una alerta sin profesional
asignado. Desde el 05-11-2026 basta con la creación: el CEPA quiere al paciente en SIGE
antes de su primera atención. Desde el 24-11-2026 basta también con la cita agendada (QA
23-11): la fecha de creación solo llega por `GET /personas` por día, y una persona que el
sync conoce por su cita (o creada antes del corte y agendada ahora) no se veía hasta ser
atendida. Idempotente: con paciente, la persona nunca vuelve a ser candidata.

Con SALUTEM_EXCLUIR_SIN_IDENTIFICACION (producción, 16-12-2026) las personas SIN
IDENTIFICACION, que son los pacientes de prueba del CEPA, nunca son candidatas. Un paciente
`historico` (carga inicial, ver `carga_pacientes`) con una cita vigente o una atención desde
el corte vuelve a `pendiente_folio` con su alerta: volvió al CEPA.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, time, timezone
from typing import Any

from sqlalchemy import and_, exists, or_, select
from sqlalchemy.orm import Session

from app.audit.service import record_audit
from app.domain.comunas import region_coherente, region_de_comuna
from app.domain.enums import EstadoRegistroPaciente, OrigenPaciente
from app.domain.enums_alertas import EstadoAlerta, TipoAlerta
from app.integrations.salutem.models import EstadoCitaSalutem
from app.models.alertas import AlertaNotif
from app.models.paciente import Paciente
from app.models.salutem_copia import SalutemAtencion, SalutemCita, SalutemPersona
from app.services.config_alertas import cargar_ventanas
from app.services.salutem_sync.alertas_control import ACTOR
from app.config import get_settings
from app.services.salutem_sync.filtro import cruce_con_paciente, es_sin_identificacion
from app.services.salutem_sync.incremental import hoy_en_santiago

CASO_TIPO = "paciente"
_TIPO = TipoAlerta.PACIENTE_PENDIENTE_FOLIO.value
_SEXOS = {"hombre": "M", "mujer": "F"}


@dataclass
class ResultadoBorradores:
    creados: int = 0
    reactivados: int = 0
    errores: list[str] = field(default_factory=list)


def _texto(valor: Any, maximo: int) -> str | None:
    if valor is None:
        return None
    limpio = str(valor).strip()
    return limpio[:maximo] or None


def _telefono(c: dict[str, Any]) -> str | None:
    """Teléfono de la persona en SALUTEM: el móvil y, si no hay, el fijo (QA-003, 25-11)."""
    return _texto(c.get("telefonoMovil"), 30) or _texto(c.get("telefonoFijo"), 30)


def _sexo(valor: Any) -> str | None:
    texto = _texto(valor, 40)
    if texto is None:
        return None
    return _SEXOS.get(texto.casefold(), "otro")


def _edad(valor: Any, hoy: date) -> int | None:
    try:
        nacimiento = datetime.strptime(str(valor).strip(), "%d-%m-%Y").date()
    except (TypeError, ValueError):
        return None
    edad = hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))
    return edad if edad >= 0 else None


def paciente_desde_persona(
    persona: SalutemPersona,
    hoy: date,
    estado: EstadoRegistroPaciente = EstadoRegistroPaciente.PENDIENTE_FOLIO,
) -> Paciente:
    """Paciente borrador con los datos de SALUTEM (sin persistir)."""
    c = persona.contenido
    nombre = " ".join(
        x for x in (_texto(c.get("nombres"), 160), _texto(c.get("apellidos"), 160)) if x
    )
    nombre = nombre or _texto(c.get("identificacion"), 160) or f"Persona SALUTEM {persona.salutem_id}"
    return Paciente(
        nombre=nombre[:160],
        rut=persona.rut,
        sexo=_sexo(c.get("sexo")),
        edad=_edad(c.get("fechaNacimiento"), hoy),
        region=region_de_comuna(c.get("comuna") if isinstance(c.get("comuna"), str) else None),
        comuna=_texto(c.get("comuna"), 80),
        telefono=_telefono(c),
        correo=_texto(c.get("email"), 120),
        salutem_persona_id=persona.salutem_id,
        estado_registro=estado.value,
        origen=OrigenPaciente.SALUTEM.value,
    )


def _es_atendida(contenido: dict[str, Any]) -> bool:
    try:
        return int(contenido.get("estadoCitaId")) == int(EstadoCitaSalutem.ATENDIDO)
    except (TypeError, ValueError):
        return False


# Estados de cita que no cuentan para el borrador: la hora ya no está (anulada) o la
# persona no llegó (inasistencia). Comparaciones sueltas, sin IN literal (Oracle, ORA-01795).
_ESTADOS_SIN_HORA = (int(EstadoCitaSalutem.ANULADO), int(EstadoCitaSalutem.NO_ASISTE))


def _con_cita_vigente(desde: date):
    """La persona tiene en la copia una cita vigente con fecha desde el corte."""
    return exists().where(
        SalutemCita.persona_id == SalutemPersona.salutem_id,
        SalutemCita.desaparecida_en.is_(None),
        SalutemCita.fecha_cita >= desde,
        SalutemCita.estado_id.is_not(None),
        and_(*(SalutemCita.estado_id != e for e in _ESTADOS_SIN_HORA)),
    )


def _candidatas(db: Session, desde: date) -> list[SalutemPersona]:
    """Personas sin paciente creadas desde el corte, con una atención Atendida desde el corte
    o con una cita vigente (no anulada ni inasistencia) con fecha desde el corte."""
    sin_paciente = ~exists().where(cruce_con_paciente())
    # Una sola consulta con join (sin listas IN literales: Oracle admite máximo 1000 elementos).
    personas: dict[int, SalutemPersona] = {}
    atendidas: set[int] = set()
    filas = db.execute(
        select(SalutemPersona, SalutemAtencion.contenido)
        .join(SalutemAtencion, SalutemAtencion.persona_id == SalutemPersona.salutem_id)
        .where(
            sin_paciente,
            SalutemAtencion.desaparecida_en.is_(None),
            SalutemAtencion.fecha_cita >= desde,
        )
        .order_by(SalutemPersona.salutem_id)
    )
    for persona, contenido in filas:
        personas.setdefault(persona.salutem_id, persona)
        if _es_atendida(contenido):
            atendidas.add(persona.salutem_id)
    creadas = db.scalars(
        select(SalutemPersona).where(
            sin_paciente,
            SalutemPersona.fecha_creacion >= datetime.combine(desde, time.min),
        )
    )
    for persona in creadas:
        personas.setdefault(persona.salutem_id, persona)
        atendidas.add(persona.salutem_id)
    # Con exists y no con join: un DISTINCT sobre la persona no corre en Oracle (contenido CLOB).
    agendadas = db.scalars(select(SalutemPersona).where(sin_paciente, _con_cita_vigente(desde)))
    for persona in agendadas:
        personas.setdefault(persona.salutem_id, persona)
        atendidas.add(persona.salutem_id)
    excluir = get_settings().salutem_excluir_sin_identificacion
    return [
        p for sid, p in sorted(personas.items())
        if sid in atendidas and not (excluir and es_sin_identificacion(p.contenido))
    ]


def alertas_activas(db: Session) -> bool:
    """La alerta de paciente pendiente de folio está activa en la configuración."""
    return cargar_ventanas(db).get(_TIPO, {}).get("activo", True)


def alertar_pendiente(db: Session, paciente: Paciente, hoy: date) -> None:
    """Alerta sin profesional asignado: hay un paciente pendiente de folio."""
    db.add(
        AlertaNotif(
            tipo=_TIPO,
            estado=EstadoAlerta.PENDIENTE.value,
            caso_id=paciente.id,
            caso_tipo=CASO_TIPO,
            usuario_id=None,
            plazo_objetivo=datetime.combine(hoy, time.min, tzinfo=timezone.utc),
            ventana_dias=0,
            email_enviado=False,
        )
    )


def crear_paciente(
    db: Session,
    persona: SalutemPersona,
    hoy: date,
    estado: EstadoRegistroPaciente,
    alertar: bool,
) -> Paciente:
    """Crea (y audita) el paciente de una persona de SALUTEM; alerta si queda pendiente."""
    paciente = paciente_desde_persona(persona, hoy, estado)
    db.add(paciente)
    db.flush()
    if alertar and estado is EstadoRegistroPaciente.PENDIENTE_FOLIO:
        alertar_pendiente(db, paciente, hoy)
    record_audit(db, actor=ACTOR, action="CREATE", entity="paciente", entity_id=str(paciente.id))
    return paciente


def _historicos_que_volvieron(db: Session, desde: date) -> list[Paciente]:
    """Pacientes históricos con una cita vigente o una atención desde el corte."""
    con_atencion = exists().where(
        SalutemAtencion.persona_id == SalutemPersona.salutem_id,
        SalutemAtencion.desaparecida_en.is_(None),
        SalutemAtencion.fecha_cita >= desde,
    )
    return list(
        db.scalars(
            select(Paciente)
            .where(
                Paciente.estado_registro == EstadoRegistroPaciente.HISTORICO.value,
                exists().where(cruce_con_paciente(), or_(con_atencion, _con_cita_vigente(desde))),
            )
            .order_by(Paciente.id)
        )
    )


def crear_borradores(db: Session, ahora: datetime, desde: date | None) -> ResultadoBorradores:
    resultado = ResultadoBorradores()
    if desde is None:
        return resultado
    hoy = hoy_en_santiago(ahora)
    alertar = alertas_activas(db)
    for persona in _candidatas(db, desde):
        try:
            with db.begin_nested():
                crear_paciente(db, persona, hoy, EstadoRegistroPaciente.PENDIENTE_FOLIO, alertar)
            resultado.creados += 1
        except Exception as e:  # noqa: BLE001 — una persona con datos raros no detiene a las demás
            resultado.errores.append(f"persona {persona.salutem_id}: {type(e).__name__}: {e}")
    for paciente in _historicos_que_volvieron(db, desde):
        try:
            with db.begin_nested():
                paciente.estado_registro = EstadoRegistroPaciente.PENDIENTE_FOLIO.value
                db.flush()
                if alertar:
                    alertar_pendiente(db, paciente, hoy)
                record_audit(
                    db, actor=ACTOR, action="UPDATE", entity="paciente", entity_id=str(paciente.id),
                    valor_anterior=EstadoRegistroPaciente.HISTORICO.value,
                    valor_nuevo=EstadoRegistroPaciente.PENDIENTE_FOLIO.value,
                )
            resultado.reactivados += 1
        except Exception as e:  # noqa: BLE001
            resultado.errores.append(f"paciente {paciente.id}: {type(e).__name__}: {e}")
    return resultado


def resolver_alerta_borrador(db: Session, paciente_id: int) -> None:
    """Resuelve las alertas abiertas de un borrador (al completarlo o descartarlo)."""
    ahora = datetime.now(timezone.utc)
    for alerta in db.scalars(
        select(AlertaNotif).where(
            AlertaNotif.caso_tipo == CASO_TIPO,
            AlertaNotif.caso_id == paciente_id,
            AlertaNotif.tipo == _TIPO,
            AlertaNotif.estado != EstadoAlerta.RESUELTA.value,
        )
    ):
        alerta.estado = EstadoAlerta.RESUELTA.value
        alerta.resuelta_en = ahora
    db.flush()


def _vacio(col):
    """Vacío igual en Postgres y Oracle (en Oracle '' ya es NULL)."""
    return or_(col.is_(None), col == "")


def completar_contacto(db: Session) -> int:
    """Rellena con SALUTEM los datos de contacto vacíos de los pacientes ya vinculados (QA-003)
    y corrige la región que no corresponde a la comuna (QA 25-11). Cada cambio queda auditado.

    Solo completa lo que está vacío en SIGE (comuna, teléfono, correo): nunca pisa un dato que
    el CEPA escribió. La copia de SALUTEM (JSON) solo se lee para los pacientes con algún dato
    vacío; la región se revisa con las columnas del paciente. Devuelve cuántos cambiaron.
    """
    cambios: dict[int, dict[str, tuple[object, object]]] = {}

    con_vacios = db.execute(
        select(Paciente, SalutemPersona.contenido)
        .join(SalutemPersona, cruce_con_paciente())
        .where(or_(_vacio(Paciente.comuna), _vacio(Paciente.telefono), _vacio(Paciente.correo)))
        .order_by(Paciente.id, SalutemPersona.salutem_id)
    ).all()
    for paciente, contenido in con_vacios:
        c = contenido or {}
        nuevos = {
            "comuna": _texto(c.get("comuna"), 80),
            "telefono": _telefono(c),
            "correo": _texto(c.get("email"), 120),
        }
        for campo, valor in nuevos.items():
            if not getattr(paciente, campo) and valor:
                cambios.setdefault(paciente.id, {})[campo] = (getattr(paciente, campo), valor)
                setattr(paciente, campo, valor)

    # Región: solo pacientes vinculados con comuna (sin leer el JSON de SALUTEM).
    vinculados = exists().where(cruce_con_paciente())
    for paciente in db.scalars(
        select(Paciente).where(vinculados, Paciente.comuna.is_not(None)).order_by(Paciente.id)
    ):
        region = region_coherente(paciente.region, paciente.comuna)
        if region and region != paciente.region:
            cambios.setdefault(paciente.id, {})["region"] = (paciente.region, region)
            paciente.region = region

    for pid, campos in cambios.items():
        record_audit(
            db, actor=ACTOR, action="UPDATE", entity="paciente", entity_id=str(pid),
            valor_anterior="|".join(f"{k}={a}" for k, (a, _) in campos.items()),
            valor_nuevo="|".join(f"{k}={n}" for k, (_, n) in campos.items()),
        )
    if cambios:
        db.flush()
    return len(cambios)
