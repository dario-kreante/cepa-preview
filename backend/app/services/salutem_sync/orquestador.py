"""Ejecuta un modo del sync: bandera, credenciales, lease, bitácora y errores.

Códigos de salida (los usa el cron):
    0 = terminó (ok, con errores de días puntuales, apagado u omitido por lease)
    1 = error (la ejecución quedó registrada con estado `error`)
    2 = SALUTEM sin credenciales configuradas
    3 = un modo manual (`vincular`, `backfill`, `pacientes`) omitido por lease o por horario:
        no hizo nada
"""

import logging
import os
import socket
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.integrations.salutem.client import SalutemStubClient
from app.integrations.salutem.protocol import SalutemClientProtocol
from app.models.salutem_sync import SalutemSyncEjecucion
from app.services.convenios_sync import sincronizar_convenios
from app.services.salutem_sync.archivos import refrescar_archivos
from app.services.salutem_sync.backfill import DIAS_FUTURO, ejecutar_backfill
from app.services.salutem_sync.bitacora import (
    abrir_ejecucion,
    cerrar_ejecucion,
    registrar_omitida,
    ultimo_inicio_ok,
)
from app.services.salutem_sync.borradores import completar_contacto, crear_borradores
from app.services.salutem_sync.carga_pacientes import MESES_HISTORICO, ejecutar_carga
from app.services.salutem_sync.citas_cepa import sincronizar_citas
from app.services.salutem_sync.diurno import ventana_caliente_diurna
from app.services.salutem_sync.incremental import (
    hoy_en_santiago,
    ventana_caliente,
    ventana_fria,
    ventana_tibia,
)
from app.services.salutem_sync.lease import soltar_lease, tomar_lease
from app.services.salutem_sync.profesionales import sincronizar_profesionales
from app.services.salutem_sync.ritmo import Ritmo
from app.services.salutem_sync.tipos import MODOS, Contadores
from app.services.salutem_sync.vinculacion import vincular

log = logging.getLogger("salutem_sync")

_VINCULAN_TODO = ("backfill", "fria")
# Modos que no están en el cron: los corre una persona, que tiene que enterarse si no
# hicieron nada porque otro proceso tenía el lease. Para el cron, omitir es normal (0).
MANUALES = ("vincular", "backfill", "pacientes")
OMITIDO = 3
# Con los límites diurnos de SALUTEM estos modos tomarían horas o días.
SOLO_NOCHE = ("backfill", "tibia", "fria")


class LeasePerdidoError(RuntimeError):
    """Otro proceso tomó el lease (este tardó más que su vigencia sin renovarlo)."""


@dataclass
class Opciones:
    desde: date | None = None
    verificar: bool = True
    dias_futuro: int = DIAS_FUTURO
    dias_vacios_para_parar: int = 365
    vincular_todo: bool = False
    # Modo `pacientes` (carga inicial de producción).
    meses_historico: int = MESES_HISTORICO
    simular: bool = False


def correr(
    modo: str,
    db: Session,
    cliente: SalutemClientProtocol,
    ritmo: Ritmo,
    *,
    ahora: Callable[[], datetime],
    habilitado: bool,
    opciones: Opciones | None = None,
    dueno: str | None = None,
) -> int:
    if modo not in MODOS:
        raise ValueError(f"Modo desconocido: {modo!r}")
    opciones = opciones or Opciones()
    if not habilitado:
        log.info("Sync SALUTEM deshabilitado (SALUTEM_SYNC_HABILITADO=false); modo %s no se ejecuta", modo)
        return 0
    if modo != "vincular" and isinstance(cliente, SalutemStubClient):
        log.error("SALUTEM sin credenciales (SALUTEM_EMPRESA / SALUTEM_API_KEY): no se sincroniza")
        return 2

    if modo in SOLO_NOCHE and ritmo.es_diurno():
        log.warning(
            "Modo %s omitido: por los límites de uso de SALUTEM solo corre entre las 18:05 y las 07:55", modo
        )
        registrar_omitida(db, modo, ahora())
        return OMITIDO if modo in MANUALES else 0
    ritmo.solo_noche = modo in SOLO_NOCHE
    diurna = modo == "caliente" and ritmo.es_diurno()

    dueno = dueno or f"{socket.gethostname()}:{os.getpid()}:{modo}"
    inicio = ahora()
    if not tomar_lease(db, dueno, inicio):
        log.info("Modo %s omitido: otro proceso tiene el lease", modo)
        registrar_omitida(db, modo, inicio)
        return OMITIDO if modo in MANUALES else 0

    def renovar() -> None:
        if not tomar_lease(db, dueno, ahora()):
            raise LeasePerdidoError(f"El lease dejó de pertenecer a {dueno}")

    ejecucion = None
    try:
        ingresos_desde = _ultimo_inicio_exitoso(db)
        # Las citas solo avanzan tras una ejecución limpia: si el paso falló, el siguiente
        # ciclo lo reintenta desde el mismo punto.
        citas_desde = ultimo_inicio_ok(db)
        ejecucion = abrir_ejecucion(db, modo, inicio)
        contadores, errores = _ejecutar_modo(
            modo, db, cliente, ritmo, inicio, opciones, renovar, diurna=diurna
        )
        vinculacion = vincular(
            db,
            ahora(),
            todo=modo in _VINCULAN_TODO or (modo == "vincular" and opciones.vincular_todo),
            ingresos_desde=ingresos_desde,
            al_avanzar=renovar,
        )
        errores = errores + vinculacion.errores
        try:
            # Los modos que vinculan todo (fría, backfill, vincular --todo) recorren toda la copia.
            completo = modo in _VINCULAN_TODO or (modo == "vincular" and opciones.vincular_todo)
            profesionales = sincronizar_profesionales(db, ahora(), None if completo else ingresos_desde)
            errores = errores + profesionales.errores
            if profesionales.creados or profesionales.actualizados:
                log.info(
                    "Profesionales: %d creados, %d actualizados, %d adoptados, %d vinculados",
                    profesionales.creados, profesionales.actualizados,
                    profesionales.adoptados, profesionales.vinculados,
                )
        except Exception as e:  # noqa: BLE001 — un fallo de este paso no debe perder el resto del ciclo
            log.exception("Modo %s: falló la sincronización de profesionales", modo)
            db.rollback()
            errores = errores + [f"profesionales: {type(e).__name__}: {e}"]
        if modo == "fria":
            try:
                convenios = sincronizar_convenios(db, cliente, ahora())
                db.commit()
                # Choques de nombre y nombres inválidos: se avisan en el log, no marcan la corrida
                # `con_errores` (si no, un choque permanente congelaría la ventana de citas).
                for m in convenios.errores:
                    log.warning("Convenios: %s", m)
                log.info(
                    "Convenios: %d creados, %d actualizados, %d desactivados, %d renombrados (%d ingresos)",
                    convenios.creados, convenios.actualizados, convenios.desactivados,
                    convenios.renombrados, convenios.ingresos_renombrados,
                )
            except Exception as e:  # noqa: BLE001 — un fallo de este paso no debe perder el resto del ciclo
                log.exception("Modo %s: falló la sincronización de convenios", modo)
                db.rollback()
                errores = errores + [f"convenios: {type(e).__name__}: {e}"]
        try:
            desde = get_settings().salutem_borradores_desde_fecha
        except ValueError as e:
            desde = None
            errores = errores + [str(e)]
        try:
            borradores = crear_borradores(db, ahora(), desde)
            errores = errores + borradores.errores
            if borradores.creados:
                log.info("Borradores de pacientes creados desde SALUTEM: %d", borradores.creados)
            if borradores.reactivados:
                log.info("Pacientes históricos que volvieron (pendientes de folio): %d", borradores.reactivados)
        except Exception as e:  # noqa: BLE001 — un fallo de este paso no debe perder el resto del ciclo
            log.exception("Modo %s: falló la creación de borradores", modo)
            db.rollback()
            errores = errores + [f"borradores: {type(e).__name__}: {e}"]
        try:
            completados = completar_contacto(db)
            if completados:
                log.info("Pacientes con contacto completado desde SALUTEM: %d", completados)
        except Exception as e:  # noqa: BLE001 — un fallo de este paso no debe perder el resto del ciclo
            log.exception("Modo %s: falló el completado de contacto", modo)
            db.rollback()
            errores = errores + [f"contacto: {type(e).__name__}: {e}"]
        try:
            citas = sincronizar_citas(
                db,
                desde=None if modo in _VINCULAN_TODO else citas_desde,
                ahora=ahora(),
                al_avanzar=renovar,
            )
            errores = errores + citas.errores
            log.info(
                "Citas SALUTEM: %d creadas, %d actualizadas, %d eliminadas, %d con estado desconocido, "
                "%d sin ingreso, %d ambiguas, %d agendadas antiguas, %d alertas de inasistencia, "
                "%d alertas de posible encuadre, %d alertas resueltas",
                citas.creadas, citas.actualizadas, citas.eliminadas, citas.estado_desconocido,
                citas.sin_ingreso, citas.ambiguas, citas.agendadas_antiguas,
                citas.alertas_inasistencia, citas.alertas_encuadre, citas.alertas_resueltas,
            )
        except Exception as e:  # noqa: BLE001 — un fallo de este paso no debe perder el resto del ciclo
            log.exception("Modo %s: falló la sincronización de citas", modo)
            db.rollback()
            errores = errores + [f"citas: {type(e).__name__}: {e}"]
        if modo == "caliente" and not diurna:  # De día la biblioteca se lee dentro de la ventana.
            archivos = refrescar_archivos(db, cliente, ritmo, ahora(), al_avanzar=renovar)
            errores = errores + archivos.errores
            log.info("Biblioteca SALUTEM: %d personas revisadas", archivos.personas)
        log.info("Modo %s terminado: %s, vinculación %s", modo, contadores, vinculacion)
        # Si otro proceso tomó el lease, esta corrida pudo pisarse con la suya: no es `ok`.
        renovar()
        cerrar_ejecucion(
            db,
            ejecucion,
            estado="con_errores" if errores else "ok",
            ahora=ahora(),
            llamadas=ritmo.llamadas,
            contadores=contadores,
            error="; ".join(errores) if errores else None,
        )
        return 0
    except Exception as e:  # noqa: BLE001 — cualquier falla debe quedar en la bitácora
        log.exception("Modo %s falló", modo)
        # Si la base misma está caída, registrar el error también falla: se loguea y
        # el código de salida igual informa el error al cron.
        try:
            db.rollback()
            if ejecucion is not None:
                cerrar_ejecucion(
                    db, ejecucion, estado="error", ahora=ahora(),
                    llamadas=ritmo.llamadas, error=f"{type(e).__name__}: {e}",
                )
        except Exception:  # noqa: BLE001
            log.exception("No se pudo registrar el error del modo %s en la bitácora", modo)
        return 1
    finally:
        try:
            soltar_lease(db, dueno)
        except Exception:  # noqa: BLE001 — el lease vence solo al cabo de DURACION
            log.exception("No se pudo soltar el lease de %s", dueno)


def _ejecutar_modo(
    modo: str,
    db: Session,
    cliente: SalutemClientProtocol,
    ritmo: Ritmo,
    inicio: datetime,
    opciones: Opciones,
    renovar: Callable[[], None],
    *,
    diurna: bool = False,
) -> tuple[Contadores, list[str]]:
    if modo == "vincular":
        return Contadores(), []
    if modo == "backfill":
        r = ejecutar_backfill(
            db, cliente, ritmo,
            hoy=hoy_en_santiago(inicio), ahora=inicio, desde=opciones.desde,
            dias_vacios_para_parar=opciones.dias_vacios_para_parar,
            dias_futuro=opciones.dias_futuro, verificar=opciones.verificar,
            al_terminar_dia=renovar,
        )
        log.info(
            "Backfill: %d días barridos, primer día con datos %s, %d atenciones recuperadas",
            r.dias_barridos, r.primer_dia_con_datos, r.atenciones_recuperadas,
        )
        if r.atenciones_anteriores:
            log.warning(
                "%d atenciones son anteriores al primer día barrido (%s): re-ejecutar con --desde más antiguo",
                r.atenciones_anteriores, r.primer_dia_barrido,
            )
        return r.contadores, r.errores
    if modo == "pacientes":
        if opciones.desde is None:
            raise ValueError("El modo pacientes necesita --desde (primer día de personas en SALUTEM)")
        c = ejecutar_carga(
            db, cliente, ritmo,
            desde=opciones.desde, hoy=hoy_en_santiago(inicio), ahora=inicio,
            meses=opciones.meses_historico, simular=opciones.simular, al_terminar_dia=renovar,
        )
        log.info(
            "Carga de pacientes%s: %d días de personas copiados; %d pendientes de folio, "
            "%d históricos, %d SIN IDENTIFICACION excluidas, %d personas ya tenían paciente",
            " (SIMULADA, no se creó nada)" if c.simulada else "",
            c.dias_copiados, c.pendientes, c.historicos, c.sin_identificacion, c.ya_en_sige,
        )
        return c.contadores, c.errores
    if diurna:
        r = ventana_caliente_diurna(db, cliente, ritmo, inicio, al_terminar_dia=renovar)
        return r.contadores, r.errores
    ventana = {"caliente": ventana_caliente, "tibia": ventana_tibia, "fria": ventana_fria}[modo]
    r = ventana(db, cliente, ritmo, inicio, al_terminar_dia=renovar)
    return r.contadores, r.errores


def _ultimo_inicio_exitoso(db: Session) -> datetime | None:
    return db.scalar(
        select(func.max(SalutemSyncEjecucion.inicio)).where(
            SalutemSyncEjecucion.estado.in_(("ok", "con_errores"))
        )
    )
