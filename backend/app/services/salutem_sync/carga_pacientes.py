"""Carga inicial de pacientes desde SALUTEM (paso a producción, acuerdo con el CEPA 16-12-2026).

Producción parte vacía: no se migra nada de QA. Los pacientes entran directo desde SALUTEM:

1. Copia todas las personas de SALUTEM, día de creación por día de creación desde `desde`
   (`GET /personas` admite un día por llamada). Cada día completo queda registrado en
   `salutem_sync_dia` (tipo 3), así que una carga interrumpida se reanuda donde quedó.
2. A cada persona sin paciente en el SIGE le crea uno, salvo a las SIN IDENTIFICACION
   (pacientes de prueba) cuando SALUTEM_EXCLUIR_SIN_IDENTIFICACION está activo:
   - con actividad en los últimos `meses` (atención, cita vigente o creación de la persona,
     incluidas las citas futuras): `pendiente_folio` con su alerta, como un borrador;
   - sin actividad en ese plazo: `historico`, sin alerta. Si vuelve a tener una cita o una
     atención, el sync lo pasa a `pendiente_folio` (ver `borradores`).

Con `simular` no crea pacientes: solo cuenta cuántos entrarían de cada tipo. La copia de
personas sí se guarda (es la copia local de SALUTEM, no datos del SIGE).
"""

import calendar
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.domain.enums import EstadoRegistroPaciente
from app.integrations.salutem.errors import SalutemError, SalutemUnavailableError
from app.integrations.salutem.limites import INTERVALOS, Consulta
from app.integrations.salutem.protocol import SalutemClientProtocol
from app.models.salutem_copia import SalutemAtencion, SalutemCita, SalutemPersona
from app.models.salutem_sync import SalutemSyncDia
from app.services.salutem_sync import copia
from app.services.salutem_sync.barrido import describir_error, es_error_de_registro
from app.services.salutem_sync.borradores import _ESTADOS_SIN_HORA, alertas_activas, crear_paciente
from app.services.salutem_sync.filtro import cruce_con_paciente, es_sin_identificacion
from app.services.salutem_sync.ritmo import Ritmo
from app.services.salutem_sync.tipos import Contadores

# `salutem_sync_dia.tipo` de los días de personas (1 y 2 son los de citas, TipoFechaCita).
TIPO_PERSONAS = 3
MESES_HISTORICO = 2
# Días seguidos en que SALUTEM no responde antes de abortar (como el backfill).
DIAS_FALLIDOS_PARA_ABORTAR = 7
_UN_DIA = timedelta(days=1)
_LOTE = 200


class CargaAbortadaError(RuntimeError):
    """SALUTEM no respondió varios días seguidos: la carga se reanuda al relanzarla."""


@dataclass
class ResultadoCarga:
    dias_copiados: int = 0
    pendientes: int = 0
    historicos: int = 0
    sin_identificacion: int = 0
    ya_en_sige: int = 0
    simulada: bool = False
    contadores: Contadores = field(default_factory=Contadores)
    errores: list[str] = field(default_factory=list)


def restar_meses(dia: date, meses: int) -> date:
    """El mismo día `meses` atrás, o el último del mes si no existe (31-12 − 2 = 31-10)."""
    anio, mes0 = divmod(dia.year * 12 + dia.month - 1 - meses, 12)
    return date(anio, mes0 + 1, min(dia.day, calendar.monthrange(anio, mes0 + 1)[1]))


def copiar_personas(
    db: Session,
    cliente: SalutemClientProtocol,
    ritmo: Ritmo,
    desde: date,
    hoy: date,
    ahora: datetime,
    resultado: ResultadoCarga,
    al_terminar_dia: Callable[[], None] = lambda: None,
) -> None:
    """Copia las personas creadas cada día desde `desde` hasta hoy, reanudando lo ya hecho."""
    if ritmo.con_limites:
        hechos = db.scalar(
            select(func.count()).select_from(SalutemSyncDia).where(
                SalutemSyncDia.tipo == TIPO_PERSONAS,
                SalutemSyncDia.fecha >= desde,
                SalutemSyncDia.fecha < hoy,
            )
        ) or 0
        faltan = (hoy - desde).days + 1 - hechos
        logging.getLogger("salutem_sync").warning(
            "Personas creadas: %d días por consultar. SALUTEM permite una consulta cada 10 minutos: "
            "tardará unas %.1f horas",
            faltan, faltan * INTERVALOS[Consulta.PERSONAS_CREADAS][1] / 3600,
        )
    fallidos_seguidos = 0
    dia = desde
    while dia <= hoy:
        if dia < hoy and db.get(SalutemSyncDia, (dia, TIPO_PERSONAS)) is not None:
            dia += _UN_DIA
            continue
        try:
            personas = ritmo.llamar(cliente.listar_personas, dia)
        except SalutemError as e:
            if not (es_error_de_registro(e) or isinstance(e, SalutemUnavailableError)):
                raise
            db.rollback()
            resultado.errores.append(f"personas creadas {dia.isoformat()}: {describir_error(e)}")
            fallidos_seguidos += 1
            if fallidos_seguidos >= DIAS_FALLIDOS_PARA_ABORTAR:
                raise CargaAbortadaError(
                    f"carga de personas abortada: {fallidos_seguidos} días fallidos seguidos "
                    f"hasta {dia.isoformat()}; se reanuda al relanzarla"
                ) from e
            dia += _UN_DIA
            continue
        fallidos_seguidos = 0
        for persona in personas:
            resultado.contadores.registrar(copia.guardar_persona(db, persona, ahora))
        # Hoy no se registra: siguen creándose personas.
        if dia < hoy:
            db.add(SalutemSyncDia(fecha=dia, tipo=TIPO_PERSONAS, citas=len(personas), completado_en=ahora))
        db.commit()
        resultado.dias_copiados += 1
        al_terminar_dia()
        dia += _UN_DIA


def _ultima_actividad(db: Session) -> dict[int, date]:
    """Persona → último día con atención, cita vigente o creación en SALUTEM."""
    ultima: dict[int, date] = {}

    def anotar(persona_id: int, dia: date | datetime | None) -> None:
        if dia is None:
            return
        if isinstance(dia, datetime):
            dia = dia.date()
        if persona_id not in ultima or dia > ultima[persona_id]:
            ultima[persona_id] = dia

    for persona_id, dia in db.execute(
        select(SalutemAtencion.persona_id, func.max(SalutemAtencion.fecha_cita))
        .where(SalutemAtencion.desaparecida_en.is_(None))
        .group_by(SalutemAtencion.persona_id)
    ):
        anotar(persona_id, dia)
    for persona_id, dia in db.execute(
        select(SalutemCita.persona_id, func.max(SalutemCita.fecha_cita))
        .where(
            SalutemCita.desaparecida_en.is_(None),
            SalutemCita.estado_id.is_not(None),
            *(SalutemCita.estado_id != e for e in _ESTADOS_SIN_HORA),
        )
        .group_by(SalutemCita.persona_id)
    ):
        anotar(persona_id, dia)
    for persona_id, creada in db.execute(
        select(SalutemPersona.salutem_id, SalutemPersona.fecha_creacion).where(
            SalutemPersona.fecha_creacion.is_not(None)
        )
    ):
        anotar(persona_id, creada)
    return ultima


def crear_pacientes(
    db: Session,
    hoy: date,
    resultado: ResultadoCarga,
    *,
    meses: int = MESES_HISTORICO,
    simular: bool = False,
    al_avanzar: Callable[[], None] = lambda: None,
) -> None:
    """Un paciente por persona de la copia sin paciente: pendiente si tuvo actividad en los
    últimos `meses`, histórico si no."""
    corte = restar_meses(hoy, meses)
    excluir = get_settings().salutem_excluir_sin_identificacion
    alertar = alertas_activas(db)
    ultima = _ultima_actividad(db)
    resultado.ya_en_sige = db.scalar(
        select(func.count()).select_from(SalutemPersona).where(exists().where(cruce_con_paciente()))
    ) or 0
    sin_paciente = db.scalars(
        select(SalutemPersona.salutem_id)
        .where(~exists().where(cruce_con_paciente()))
        .order_by(SalutemPersona.salutem_id)
    ).all()
    hechos = 0
    for salutem_id in sin_paciente:
        persona = db.get(SalutemPersona, salutem_id)
        if excluir and es_sin_identificacion(persona.contenido):
            resultado.sin_identificacion += 1
            continue
        reciente = ultima.get(salutem_id, date.min) >= corte
        estado = EstadoRegistroPaciente.PENDIENTE_FOLIO if reciente else EstadoRegistroPaciente.HISTORICO
        if not simular:
            try:
                with db.begin_nested():
                    crear_paciente(db, persona, hoy, estado, alertar)
            except Exception as e:  # noqa: BLE001 — una persona con datos raros no detiene a las demás
                resultado.errores.append(f"persona {salutem_id}: {type(e).__name__}: {e}")
                continue
        if reciente:
            resultado.pendientes += 1
        else:
            resultado.historicos += 1
        hechos += 1
        if hechos % _LOTE == 0:
            if not simular:
                db.commit()
            al_avanzar()
    if not simular:
        db.commit()


def ejecutar_carga(
    db: Session,
    cliente: SalutemClientProtocol,
    ritmo: Ritmo,
    *,
    desde: date,
    hoy: date,
    ahora: datetime,
    meses: int = MESES_HISTORICO,
    simular: bool = False,
    al_terminar_dia: Callable[[], None] = lambda: None,
) -> ResultadoCarga:
    resultado = ResultadoCarga(simulada=simular)
    copiar_personas(db, cliente, ritmo, desde, hoy, ahora, resultado, al_terminar_dia)
    crear_pacientes(db, hoy, resultado, meses=meses, simular=simular, al_avanzar=al_terminar_dia)
    return resultado
