"""Ciclo caliente en horario de atención, dentro de los límites de uso de SALUTEM.

De 08:01 a 18:00 SALUTEM permite 5 listados de citas y 1 atención por minuto. Barrer la ventana
completa de la caliente (22 días × 9 estados) tomaría más de 40 minutos, así que cada ciclo de
10 minutos hace:

1. Personas creadas hoy (una consulta).
2. Citas creadas hoy y citas de hoy: lo que el CEPA necesita ver pronto.
3. Otros días de la ventana (-7..+14) por turnos, mientras quede tiempo.

Entre un listado de citas y el siguiente hay 12 segundos libres. Ahí se piden, cuando hay cupo,
las atenciones recién atendidas, la re-lectura de los controles de hoy y ayer, y la biblioteca
de las personas con control reciente: cada tipo de consulta tiene su propio límite.

Lo que no alcance queda para la noche, cuando caliente, tibia y fría barren todo.
"""

import time
from collections.abc import Callable
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import clave_especialidad, get_settings
from app.integrations.salutem.errors import SalutemError
from app.integrations.salutem.limites import Consulta
from app.integrations.salutem.models import TipoFechaCita
from app.integrations.salutem.protocol import SalutemClientProtocol
from app.models.salutem_copia import SalutemAtencion, SalutemCita
from app.services.salutem_sync.archivos import (
    ResultadoArchivos,
    personas_con_control_reciente,
    refrescar_archivos_de,
)
from app.services.salutem_sync.barrido import (
    ESTADOS_CON_ATENCION,
    barrer_dia,
    describir_error,
    es_error_de_registro,
    traer_atencion,
)
from app.services.salutem_sync.incremental import (
    CALIENTE_CONTROLES_DIAS,
    CALIENTE_DIAS_ADELANTE,
    CALIENTE_DIAS_ATRAS,
    ResultadoVentana,
    copiar_personas_del_ciclo,
    hoy_en_santiago,
    numero_de_ciclo,
)
from app.services.salutem_sync.ritmo import Ritmo

_UN_DIA = timedelta(days=1)
# Un día son 9 listados (~112 s). Pasado este tiempo no se empieza otro, para terminar antes
# de que parta el ciclo siguiente.
SIN_MAS_DIAS_TRAS_S = 450.0
MAX_DIAS_POR_CICLO = 3
# Avance del turno entre ciclos. Es menor que MAX_DIAS_POR_CICLO y no divide a los 21 días:
# así un día que quedó último y sin tiempo parte primero más adelante.
AVANCE_DIAS = 2
AVANCE_BIBLIOTECA = 10


def dias_del_ciclo(hoy: date, ciclo: int) -> list[date]:
    """Los días de la ventana, salvo hoy, que le tocan a este ciclo."""
    otros = [
        hoy + i * _UN_DIA for i in range(-CALIENTE_DIAS_ATRAS, CALIENTE_DIAS_ADELANTE + 1) if i != 0
    ]
    inicio = ciclo * AVANCE_DIAS
    return [otros[(inicio + i) % len(otros)] for i in range(MAX_DIAS_POR_CICLO)]


class _Intercalado:
    """Consultas con límite propio que se hacen entre un listado de citas y el siguiente."""

    def __init__(
        self,
        db: Session,
        cliente: SalutemClientProtocol,
        ritmo: Ritmo,
        ahora: datetime,
        resultado: ResultadoVentana,
    ) -> None:
        self._db, self._cliente, self._ritmo, self._ahora = db, cliente, ritmo, ahora
        self._resultado = resultado
        self._hoy = hoy_en_santiago(ahora)
        self._pedidas: set[int] = set()
        self._pasos = 0
        self._atenciones = 0
        self._controles = self._controles_por_releer()
        personas = personas_con_control_reciente(db, ahora)
        inicio = numero_de_ciclo(ahora) * AVANCE_BIBLIOTECA % len(personas) if personas else 0
        self._personas = personas[inicio:] + personas[:inicio]
        self._archivos = ResultadoArchivos()

    def __call__(self) -> None:
        self._pasos += 1
        if self._ritmo.hay_cupo(Consulta.ATENCION):
            self._una_atencion()
        # Una de cada dos: el resto del cupo queda para quien abre la biblioteca en pantalla.
        if self._pasos % 2 == 0 and self._personas and self._ritmo.hay_cupo(Consulta.ARCHIVOS_PERSONA):
            self._una_biblioteca()

    def _una_atencion(self) -> None:
        # Dos nuevas por cada control releído, para que ninguna cola frene a la otra.
        self._atenciones += 1
        if self._atenciones % 3 == 0:
            clave = self._siguiente_control() or self._siguiente_nueva()
        else:
            clave = self._siguiente_nueva() or self._siguiente_control()
        if clave is None:
            return
        persona_id, cita_id = clave
        self._pedidas.add(cita_id)
        try:
            traer_atencion(
                self._db, self._cliente, self._ritmo, persona_id, cita_id,
                self._ahora, self._resultado.contadores,
            )
        except SalutemError as e:
            if not es_error_de_registro(e):
                raise
            self._resultado.errores.append(f"cita {cita_id}: {describir_error(e)}")

    def _siguiente_nueva(self) -> tuple[int, int] | None:
        """La cita atendida más reciente que aún no tiene su atención en la copia."""
        filas = self._db.execute(
            select(SalutemCita.persona_id, SalutemCita.cita_id)
            .outerjoin(SalutemAtencion, SalutemAtencion.cita_id == SalutemCita.cita_id)
            .where(
                SalutemCita.estado_id.in_(ESTADOS_CON_ATENCION),
                SalutemCita.fecha_cita >= self._hoy - CALIENTE_DIAS_ATRAS * _UN_DIA,
                SalutemCita.fecha_cita <= self._hoy,
                SalutemCita.desaparecida_en.is_(None),
                SalutemAtencion.cita_id.is_(None),
            )
            .order_by(SalutemCita.cambiado_en.desc(), SalutemCita.cita_id)
        ).all()
        return next(((p, c) for p, c in filas if c not in self._pedidas), None)

    def _controles_por_releer(self) -> list[tuple[int, int]]:
        """Controles médicos de hoy y ayer, primero el que hace más que no se lee."""
        especialidades = get_settings().salutem_especialidades_control_set
        filas = self._db.execute(
            select(SalutemAtencion.persona_id, SalutemAtencion.cita_id, SalutemAtencion.contenido)
            .where(
                SalutemAtencion.fecha_cita >= self._hoy - CALIENTE_CONTROLES_DIAS * _UN_DIA,
                SalutemAtencion.fecha_cita <= self._hoy,
                SalutemAtencion.desaparecida_en.is_(None),
            )
            .order_by(SalutemAtencion.visto_ultima_vez, SalutemAtencion.cita_id)
        ).all()
        return [
            (persona_id, cita_id)
            for persona_id, cita_id, contenido in filas
            if clave_especialidad((contenido or {}).get("especialidadNombre")) in especialidades
        ]

    def _siguiente_control(self) -> tuple[int, int] | None:
        while self._controles:
            clave = self._controles.pop(0)
            if clave[1] not in self._pedidas:
                return clave
        return None

    def _una_biblioteca(self) -> None:
        antes = len(self._archivos.errores)
        if not refrescar_archivos_de(
            self._db, self._cliente, self._ritmo, self._personas.pop(0), self._ahora, self._archivos
        ):
            self._personas = []
        self._resultado.errores.extend(self._archivos.errores[antes:])


def ventana_caliente_diurna(
    db: Session,
    cliente: SalutemClientProtocol,
    ritmo: Ritmo,
    ahora: datetime,
    al_terminar_dia: Callable[[], None] = lambda: None,
    reloj: Callable[[], float] | None = None,
) -> ResultadoVentana:
    reloj = reloj or time.monotonic
    inicio = reloj()
    resultado = ResultadoVentana()
    hoy = hoy_en_santiago(ahora)
    copiar_personas_del_ciclo(db, cliente, ritmo, ahora, resultado)
    intercalado = _Intercalado(db, cliente, ritmo, ahora, resultado)

    def barrer(dia: date, tipo: TipoFechaCita) -> None:
        barrido = barrer_dia(
            db, cliente, ritmo, dia, tipo, ahora, traer_atenciones=False, tras_estado=intercalado
        )
        resultado.contadores.sumar(barrido.contadores)
        resultado.errores.extend(barrido.errores)
        al_terminar_dia()

    barrer(hoy, TipoFechaCita.FECHA_CREACION)
    barrer(hoy, TipoFechaCita.FECHA_CITA)
    for dia in dias_del_ciclo(hoy, numero_de_ciclo(ahora)):
        if reloj() - inicio > SIN_MAS_DIAS_TRAS_S:
            break
        barrer(dia, TipoFechaCita.FECHA_CITA)
    return resultado
