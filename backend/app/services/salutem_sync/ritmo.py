"""Ritmo de llamadas a SALUTEM: limita la frecuencia y reintenta caídas.

Solo se reintenta `SalutemUnavailableError` (timeout, cuerpo ilegible). Una
credencial rechazada o una petición inválida no mejoran insistiendo.

Los límites por tipo de consulta los aplica el cliente (`integrations/salutem/limites.py`);
acá se consultan para decidir qué hacer según el horario.
"""

import time
from collections.abc import Callable
from typing import Any, TypeVar

from app.integrations.salutem.errors import SalutemUnavailableError
from app.integrations.salutem.limites import Consulta, Limitador

T = TypeVar("T")

ESPERAS_REINTENTO_S = (2.0, 4.0, 8.0)


class HorarioDiurnoError(RuntimeError):
    """Un modo que solo corre de noche llegó al horario de atención de SALUTEM."""


class Ritmo:
    def __init__(
        self,
        llamadas_por_seg: float,
        *,
        dormir: Callable[[float], None] = time.sleep,
        reloj: Callable[[], float] = time.monotonic,
        esperas_reintento: tuple[float, ...] = ESPERAS_REINTENTO_S,
        limitador: Limitador | None = None,
    ) -> None:
        self._limitador = limitador
        # Lo fija el orquestador en los modos que no caben en los límites diurnos.
        self.solo_noche = False
        self._intervalo = 1.0 / llamadas_por_seg if llamadas_por_seg > 0 else 0.0
        self._dormir = dormir
        self._reloj = reloj
        self._esperas = esperas_reintento
        self._ultima: float | None = None
        self.llamadas = 0

    @property
    def con_limites(self) -> bool:
        return self._limitador is not None

    def es_diurno(self) -> bool:
        """True si rigen los límites diurnos de SALUTEM. Siempre False sin límites."""
        return self._limitador is not None and self._limitador.es_diurno()

    def hay_cupo(self, consulta: Consulta, margen_s: float = 0.0) -> bool:
        return self._limitador is None or self._limitador.hay_cupo(consulta, margen_s)

    def llamar(self, fn: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        for intento in range(len(self._esperas) + 1):
            if self.solo_noche and self.es_diurno():
                raise HorarioDiurnoError(
                    "Se cortó al empezar el horario de atención de SALUTEM; relanzar después de las 18:05"
                )
            self._esperar_turno()
            self.llamadas += 1
            try:
                return fn(*args, **kwargs)
            except SalutemUnavailableError:
                if intento == len(self._esperas):
                    raise
                self._dormir(self._esperas[intento])
        raise AssertionError("inalcanzable")

    def _esperar_turno(self) -> None:
        if self._ultima is not None and self._intervalo:
            falta = self._intervalo - (self._reloj() - self._ultima)
            if falta > 0:
                self._dormir(falta)
        self._ultima = self._reloj()
