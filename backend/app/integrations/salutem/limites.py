"""Límites de uso de la API de SALUTEM (anexo de FabricApp, 22-12-2026).

SALUTEM bloquea la integración completa cuando se superan. Los límites son por tipo de
consulta y más estrictos en horario de atención (08:01 a 18:00).

Las llamadas se espacian de forma pareja en vez de gastarse en ráfaga: "5 por minuto" es una
cada 12,4 s. Así se cumple tanto si SALUTEM cuenta por minuto calendario como si usa una
ventana móvil, y queda un margen para la latencia de la red.

El turno de cada tipo se guarda en un archivo con `flock`, porque la API web y los procesos
del cron son procesos distintos y SALUTEM los cuenta juntos.
"""

import fcntl
import json
import time
from collections.abc import Callable
from datetime import datetime
from datetime import time as hora
from enum import Enum
from pathlib import Path
from zoneinfo import ZoneInfo

from app.integrations.salutem.errors import SalutemLimiteError

ZONA = ZoneInfo("America/Santiago")
# El anexo dice 08:01 a 18:00. Se toma un margen por si los relojes no coinciden.
INICIO_DIURNO = hora(7, 55)
FIN_DIURNO = hora(18, 5)
# Un turno reservado más allá de esto no es una cola real: el reloj retrocedió o el archivo
# está dañado.
_RESERVA_MAXIMA_S = 3600.0


class Consulta(str, Enum):
    CITAS = "citas"
    ATENCION = "atencion"
    ATENCIONES_PERSONA = "atenciones_persona"
    PERSONA = "persona"
    PERSONAS_CREADAS = "personas_creadas"
    ARCHIVOS_PERSONA = "archivos_persona"
    ARCHIVO = "archivo"
    # `/financiadores` no figura en el anexo: se trata con cautela.
    OTRA = "otra"


# Segundos entre llamadas del mismo tipo: (diurno, nocturno).
INTERVALOS: dict[Consulta, tuple[float, float]] = {
    Consulta.CITAS: (12.4, 0.25),  # 5/min · 5/s
    Consulta.ATENCION: (62.0, 0.25),  # 1/min · 300/min
    Consulta.ATENCIONES_PERSONA: (12.4, 0.25),  # 5/min · 5/s
    Consulta.PERSONA: (12.4, 0.25),  # 5/min · 5/s
    Consulta.PERSONAS_CREADAS: (605.0, 605.0),  # 1 cada 10 min a toda hora
    Consulta.ARCHIVOS_PERSONA: (12.4, 0.25),  # 5/min · 5/s
    Consulta.ARCHIVO: (62.0, 0.25),  # 1/min · 300/min
    Consulta.OTRA: (12.4, 1.0),
}


def es_horario_diurno(momento: datetime) -> bool:
    return INICIO_DIURNO <= momento.astimezone(ZONA).time() < FIN_DIURNO


class Limitador:
    def __init__(
        self,
        archivo: Path,
        *,
        reloj: Callable[[], float] = time.time,
        dormir: Callable[[float], None] = time.sleep,
    ) -> None:
        self._archivo = archivo
        self._reloj = reloj
        self._dormir = dormir

    def es_diurno(self) -> bool:
        return es_horario_diurno(datetime.fromtimestamp(self._reloj(), ZONA))

    def hay_cupo(self, consulta: Consulta, margen_s: float = 0.0) -> bool:
        """True si la consulta podría salir ya (o en a lo más `margen_s` segundos)."""
        return self._turno(consulta, espera_maxima_s=margen_s, reservar=False) <= margen_s

    def esperar_turno(self, consulta: Consulta, espera_maxima_s: float | None = None) -> None:
        """Reserva el próximo turno y duerme hasta que llegue.

        Con `espera_maxima_s`, si el turno queda más lejos no lo reserva y lanza
        `SalutemLimiteError`: una pantalla no puede quedar minutos esperando.
        """
        espera = self._turno(consulta, espera_maxima_s, reservar=True)
        if espera_maxima_s is not None and espera > espera_maxima_s:
            raise SalutemLimiteError(espera)
        if espera > 0:
            self._dormir(espera)

    def _turno(self, consulta: Consulta, espera_maxima_s: float | None, *, reservar: bool) -> float:
        self._archivo.parent.mkdir(parents=True, exist_ok=True)
        with self._archivo.open("a+", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            ahora = self._reloj()
            turnos = self._leer(f, ahora)
            diurno, nocturno = INTERVALOS[consulta]
            intervalo = diurno if es_horario_diurno(datetime.fromtimestamp(ahora, ZONA)) else nocturno
            anterior = turnos.get(consulta.value)
            if anterior is not None and anterior - ahora > _RESERVA_MAXIMA_S:
                anterior = ahora
            turno = ahora if anterior is None else max(ahora, anterior + intervalo)
            espera = turno - ahora
            if reservar and (espera_maxima_s is None or espera <= espera_maxima_s):
                turnos[consulta.value] = turno
                f.seek(0)
                f.truncate()
                json.dump(turnos, f)
                f.flush()
            return espera

    @staticmethod
    def _leer(f, ahora: float) -> dict[str, float]:
        f.seek(0)
        texto = f.read()
        if not texto.strip():
            return {}
        try:
            return {str(k): float(v) for k, v in json.loads(texto).items()}
        except (ValueError, TypeError, AttributeError):
            # Archivo dañado: no se sabe cuándo fue la última llamada, así que se asume recién.
            return {c.value: ahora for c in Consulta}
