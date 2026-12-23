"""Ventanas del sync incremental (solo lectura, D12).

- caliente (cada 5 min): personas y citas creadas hoy + citas de -7..+14 días, y re-lectura de los
  controles médicos de hoy y ayer (el médico suele completar la licencia o la receta al día
  siguiente, y la alerta no debe esperar a la tibia). El CEPA espera ver en SIGE lo que hace
  en SALUTEM en 5 minutos, también al atender o anular citas de otros días (QA-005, 29-10).
- tibia (cada hora): personas creadas en la última semana, citas de -7..+30 días y re-lectura
  de atenciones de la última semana. Las personas se copian aunque no tengan citas: el paciente
  borrador nace con la persona (05-11-2026).
- fría (cada noche): citas de -90..+180 días y re-lectura de atenciones del último mes.

Con los límites de uso de SALUTEM (producción, `integrations/salutem/limites.py`) estas ventanas
solo caben de noche; de día la caliente usa `diurno.py`. El listado de personas creadas admite
una consulta cada 10 minutos a toda hora: lo hace solo la caliente (`dia_de_personas`).

"Hoy" es el día en Santiago: SALUTEM trabaja en hora local.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.config import get_settings
from app.integrations.salutem.limites import Consulta
from app.integrations.salutem.models import TipoFechaCita
from app.integrations.salutem.protocol import SalutemClientProtocol
from app.integrations.salutem.errors import SalutemError
from app.services.salutem_sync import copia
from app.services.salutem_sync.barrido import (
    barrer_dia,
    describir_error,
    es_error_de_registro,
    refrescar_atenciones,
)
from app.services.salutem_sync.ritmo import Ritmo
from app.services.salutem_sync.tipos import Contadores

ZONA = ZoneInfo("America/Santiago")
_UN_DIA = timedelta(days=1)

CALIENTE_DIAS_ATRAS, CALIENTE_DIAS_ADELANTE = 7, 14
CALIENTE_CONTROLES_DIAS = 1
TIBIA_DIAS_ATRAS, TIBIA_DIAS_ADELANTE, TIBIA_ATENCIONES_DIAS = 7, 30, 7
FRIA_DIAS_ATRAS, FRIA_DIAS_ADELANTE, FRIA_ATENCIONES_DIAS = 90, 180, 30
# Cada cuánto corre la caliente con los límites de SALUTEM (crontab de producción).
CICLO_CON_LIMITES_S = 600
# Si el ciclo anterior partió unos segundos tarde, vale la pena esperar el turno.
MARGEN_PERSONAS_S = 30.0


@dataclass
class ResultadoVentana:
    contadores: Contadores = field(default_factory=Contadores)
    errores: list[str] = field(default_factory=list)


def hoy_en_santiago(ahora: datetime) -> date:
    return ahora.astimezone(ZONA).date()


def _barrer(
    db: Session,
    cliente: SalutemClientProtocol,
    ritmo: Ritmo,
    dias: list[date],
    tipo: TipoFechaCita,
    ahora: datetime,
    resultado: ResultadoVentana,
    al_terminar_dia: Callable[[], None],
) -> None:
    for dia in dias:
        barrido = barrer_dia(db, cliente, ritmo, dia, tipo, ahora)
        resultado.contadores.sumar(barrido.contadores)
        resultado.errores.extend(barrido.errores)
        al_terminar_dia()


def _copiar_personas_creadas(
    db: Session,
    cliente: SalutemClientProtocol,
    ritmo: Ritmo,
    dias: list[date],
    ahora: datetime,
    resultado: ResultadoVentana,
) -> None:
    """Copia las personas creadas esos días (un día por llamada: SALUTEM no admite más)."""
    for dia in dias:
        try:
            personas = ritmo.llamar(cliente.listar_personas, dia)
        except SalutemError as e:
            if not es_error_de_registro(e):
                raise
            resultado.errores.append(f"personas creadas {dia.isoformat()}: {describir_error(e)}")
            continue
        for persona in personas:
            resultado.contadores.registrar(copia.guardar_persona(db, persona, ahora))
        db.commit()


def _rango(hoy: date, atras: int, adelante: int) -> list[date]:
    return [hoy + i * _UN_DIA for i in range(-atras, adelante + 1)]


def numero_de_ciclo(ahora: datetime) -> int:
    """Contador que avanza uno por ciclo de la caliente: reparte el trabajo sin guardar estado."""
    return int(ahora.timestamp()) // CICLO_CON_LIMITES_S


def dia_de_personas(ahora: datetime) -> date:
    """Qué día de personas creadas pedir en este ciclo, con una sola consulta disponible.

    De madrugada no se crean pacientes: ahí se repasan los últimos 7 días, por si el sync
    estuvo detenido. El resto del día, hoy.
    """
    local = ahora.astimezone(ZONA)
    atras = numero_de_ciclo(ahora) % (TIBIA_DIAS_ATRAS + 1) if local.hour < 7 else 0
    return local.date() - atras * _UN_DIA


def copiar_personas_del_ciclo(
    db: Session, cliente: SalutemClientProtocol, ritmo: Ritmo, ahora: datetime, resultado: ResultadoVentana
) -> None:
    if ritmo.hay_cupo(Consulta.PERSONAS_CREADAS, MARGEN_PERSONAS_S):
        _copiar_personas_creadas(db, cliente, ritmo, [dia_de_personas(ahora)], ahora, resultado)


def ventana_caliente(
    db: Session,
    cliente: SalutemClientProtocol,
    ritmo: Ritmo,
    ahora: datetime,
    al_terminar_dia: Callable[[], None] = lambda: None,
) -> ResultadoVentana:
    resultado = ResultadoVentana()
    local = ahora.astimezone(ZONA)
    hoy = local.date()
    # En la primera hora del día también se barre la creación de ayer: lo creado en sus
    # últimos minutos aún no se barrió. Restar una hora real (sobre `ahora`, no sobre la
    # hora local, cuya aritmética es de reloj) en vez de mirar `hour < 1` cubre el salto
    # 24:00→01:00 del cambio de horario y una corrida perdida cerca de la medianoche.
    creacion = sorted({hoy_en_santiago(ahora - timedelta(hours=1)), hoy})
    if ritmo.con_limites:
        copiar_personas_del_ciclo(db, cliente, ritmo, ahora, resultado)
    else:
        _copiar_personas_creadas(db, cliente, ritmo, creacion, ahora, resultado)
    _barrer(db, cliente, ritmo, creacion, TipoFechaCita.FECHA_CREACION, ahora, resultado, al_terminar_dia)
    _barrer(
        db, cliente, ritmo, _rango(hoy, CALIENTE_DIAS_ATRAS, CALIENTE_DIAS_ADELANTE),
        TipoFechaCita.FECHA_CITA, ahora, resultado, al_terminar_dia,
    )
    # Solo controles médicos: son pocos por día y son los que disparan las alertas de
    # licencia y receta. Releer todas las atenciones queda para la tibia (cada hora).
    resultado.contadores.sumar(
        refrescar_atenciones(
            db, cliente, ritmo, hoy - CALIENTE_CONTROLES_DIAS * _UN_DIA, hoy, ahora,
            al_avanzar=al_terminar_dia, errores=resultado.errores,
            especialidades=get_settings().salutem_especialidades_control_set,
        )
    )
    return resultado


def ventana_tibia(
    db: Session,
    cliente: SalutemClientProtocol,
    ritmo: Ritmo,
    ahora: datetime,
    al_terminar_dia: Callable[[], None] = lambda: None,
) -> ResultadoVentana:
    resultado = ResultadoVentana()
    hoy = hoy_en_santiago(ahora)
    if not ritmo.con_limites:
        _copiar_personas_creadas(db, cliente, ritmo, _rango(hoy, TIBIA_DIAS_ATRAS, 0), ahora, resultado)
    _barrer(
        db, cliente, ritmo, _rango(hoy, TIBIA_DIAS_ATRAS, TIBIA_DIAS_ADELANTE),
        TipoFechaCita.FECHA_CITA, ahora, resultado, al_terminar_dia,
    )
    resultado.contadores.sumar(
        refrescar_atenciones(
            db, cliente, ritmo, hoy - TIBIA_ATENCIONES_DIAS * _UN_DIA, hoy, ahora,
            al_avanzar=al_terminar_dia, errores=resultado.errores,
        )
    )
    return resultado


def ventana_fria(
    db: Session,
    cliente: SalutemClientProtocol,
    ritmo: Ritmo,
    ahora: datetime,
    al_terminar_dia: Callable[[], None] = lambda: None,
) -> ResultadoVentana:
    resultado = ResultadoVentana()
    hoy = hoy_en_santiago(ahora)
    _barrer(
        db, cliente, ritmo, _rango(hoy, FRIA_DIAS_ATRAS, FRIA_DIAS_ADELANTE),
        TipoFechaCita.FECHA_CITA, ahora, resultado, al_terminar_dia,
    )
    resultado.contadores.sumar(
        refrescar_atenciones(
            db, cliente, ritmo, hoy - FRIA_ATENCIONES_DIAS * _UN_DIA, hoy, ahora,
            al_avanzar=al_terminar_dia, errores=resultado.errores,
        )
    )
    return resultado
