"""Motor de evaluación de plazos perentorios — CEPA-100.

Diseño: función pura ``evaluar_plazos()``.
  - Entrada:  lista de HitoPlazos + fecha ``hoy`` + set de alertas activas.
  - Salida:   lista de ResultadoAlerta a crear (sin efectos secundarios).
  - Sin BD, sin red → completamente testeable como función unitaria.

El job de revisión (``ejecutar_job_alertas``) construye los HitoPlazos
consultando la BD y llama a esta función.

Relación con otras tablas de alertas (DD-F / Decisión de diseño):
  • ``alerta`` (tabla EPIC-02, modelo farmacos.Alerta):  almacén específico
    de recetas farmacológicas — permanece en su flujo de dominio EPIC-02.
  • ``alerta_licencia`` (tabla EPIC-07):  almacén específico de alertas de
    licencias médicas — permanece en su flujo de dominio EPIC-07.
  • ``alerta_notif`` (este módulo):  panel unificado in-app que cubre los 7
    tipos de alerta directamente desde las tablas de dominio, sin duplicar
    los registros de las dos tablas anteriores.

Destinatario de la alerta (PA / P8):
  Toda alerta se guarda con ``usuario_id = None`` y queda en el panel general.
  ``Ingreso.profesional_id`` apunta al catálogo de profesionales, no a ``usuario``,
  así que no sirve como destinatario. La regla vive en ``_resolver_usuario`` y se
  cambiará cuando el CEPA defina quién recibe cada alerta (P8 del diseño
  2026-10-16-cita-desde-salutem) y exista un vínculo profesional↔usuario.

Idempotencia (RN-4 / DD-D):
  La clave de idempotencia es ``(caso_id, tipo, plazo_objetivo)`` para que
  un nuevo plazo posterior al mismo caso genere una alerta distinta.

Desviación 1: el modelo ORM se llama AlertaNotif (tabla ``alerta_notif``)
para coexistir con ``app.models.farmacos.Alerta`` (tabla ``alerta``,
EPIC-02).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import false, func, or_, select
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Tipos de datos (DTOs del motor — no son modelos ORM)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HitoPlazos:
    """Representa un plazo perentorio a evaluar.

    tipo:              valor de TipoAlerta (str)
    caso_id:           PK del objeto disparador
    caso_tipo:         'ingreso' | 'oda' | 'ept' | 'licencia'
    usuario_id:        PK del usuario destinatario (None si sin asignar)
    plazo_objetivo:    date del plazo perentorio
    ventana_dias:      días de anticipación configurados
    usar_dias_habiles: True → cálculo en días hábiles; False → días calendario
    desde / hasta:     rango fijo de fechas (ambas inclusivas). Si ``desde`` viene, la alerta
                       rige entre ``desde`` y ``hasta`` (o ``plazo_objetivo`` si falta) y
                       ``ventana_dias`` solo se guarda como dato. Lo usa el plazo EPT/ISL
                       (QA-005: del día 18 al 20 posterior al ingreso, días corridos).
    """

    tipo: str
    caso_id: int
    caso_tipo: str
    usuario_id: int | None
    plazo_objetivo: date
    ventana_dias: int
    usar_dias_habiles: bool = False
    desde: date | None = None
    hasta: date | None = None


@dataclass
class ResultadoAlerta:
    """DTO devuelto por evaluar_plazos; se persistirá como fila en ``alerta_notif``."""

    tipo: str
    caso_id: int
    caso_tipo: str
    usuario_id: int | None
    plazo_objetivo: date
    ventana_dias: int


# ---------------------------------------------------------------------------
# Helper: cálculo de días hábiles
# ---------------------------------------------------------------------------


def dias_habiles_hasta(hoy: date, plazo: date, festivos: frozenset[date] = frozenset()) -> int:
    """Devuelve el número de días hábiles (lun–vie, sin festivos) entre hoy (exclusivo) y
    plazo (inclusivo).

    Negativo si el plazo ya pasó. ``festivos`` viene de la tabla ``festivo`` (COMP-2609-07).
    """
    if plazo <= hoy:
        delta = 0
        cursor = plazo
        while cursor < hoy:
            if cursor.weekday() < 5 and cursor not in festivos:  # 0=lunes … 4=viernes
                delta -= 1
            cursor = cursor + timedelta(days=1)
        return delta

    habiles = 0
    cursor = hoy + timedelta(days=1)
    while cursor <= plazo:
        if cursor.weekday() < 5 and cursor not in festivos:
            habiles += 1
        cursor += timedelta(days=1)
    return habiles


# ---------------------------------------------------------------------------
# Motor puro
# ---------------------------------------------------------------------------


def evaluar_plazos(
    hitos: list[HitoPlazos],
    *,
    hoy: date | None = None,
    alertas_activas: set[tuple] | None = None,
    festivos: frozenset[date] = frozenset(),
) -> list[ResultadoAlerta]:
    """Evalúa una lista de hitos y devuelve los que deben generar una nueva alerta.

    Args:
        hitos:           lista de plazos a evaluar.
        hoy:             fecha de referencia (default: date.today()).
        alertas_activas: set de (caso_id, tipo, plazo_objetivo) ya activos —
                         para idempotencia (CA-7 / RN-4 / DD-D).
                         El tercer elemento del tuple es la fecha normalizada a
                         ``date`` para comparación uniforme.

    Returns:
        Lista de ResultadoAlerta que el llamador persistirá en la BD.
    """
    if hoy is None:
        hoy = date.today()
    if alertas_activas is None:
        alertas_activas = set()

    resultados: list[ResultadoAlerta] = []
    for hito in hitos:
        clave = (hito.caso_id, hito.tipo, hito.plazo_objetivo)
        if clave in alertas_activas:
            continue  # idempotencia: ya existe alerta activa para este (caso, tipo, plazo)

        if hito.desde is not None:
            en_ventana = hito.desde <= hoy <= (hito.hasta or hito.plazo_objetivo)
        else:
            if hito.usar_dias_habiles:
                dias_restantes = dias_habiles_hasta(hoy, hito.plazo_objetivo, festivos)
            else:
                dias_restantes = (hito.plazo_objetivo - hoy).days
            en_ventana = 0 <= dias_restantes <= hito.ventana_dias

        if en_ventana:
            resultados.append(
                ResultadoAlerta(
                    tipo=hito.tipo,
                    caso_id=hito.caso_id,
                    caso_tipo=hito.caso_tipo,
                    usuario_id=hito.usuario_id,
                    plazo_objetivo=hito.plazo_objetivo,
                    ventana_dias=hito.ventana_dias,
                )
            )
    return resultados


# ---------------------------------------------------------------------------
# Job de revisión: construye hitos desde la BD y persiste alertas
# ---------------------------------------------------------------------------

from app.domain.enums_alertas import EstadoAlerta, TipoAlerta  # noqa: E402
from app.models.alertas import AlertaNotif  # noqa: E402

# Ventanas de aviso por defecto (días). La fuente vigente es la tabla config_alerta
# (COMP-2609-07); estos valores son el respaldo si la tabla está vacía o le falta un tipo.
VENTANAS_DEFAULT: dict[str, dict] = {
    TipoAlerta.VENCIMIENTO_LICENCIA.value: {"dias": 3, "habiles": True},
    TipoAlerta.PLAZO_EPT.value:            {"dias": 5, "habiles": True},
    TipoAlerta.PLAZO_ISL.value:            {"dias": 5, "habiles": True},
    TipoAlerta.RECETA_POR_RENOVAR.value:   {"dias": 5, "habiles": False},
    TipoAlerta.ODA_POR_VENCER.value:       {"dias": 7, "habiles": False},
    TipoAlerta.CONTROL_MEDICO.value:       {"dias": 7, "habiles": False},
    TipoAlerta.CONSENTIMIENTO_PENDIENTE.value: {"dias": 30, "habiles": False},
    # CEPA-075: "dias" = límite superior del tramo umbral de GAF. Desactivada por defecto:
    # sin criterio de la contraparte no se alerta (RN-2); 30 es provisorio (COMP-2609-13).
    TipoAlerta.GAF_LICENCIA.value: {"dias": 30, "habiles": False, "activo": False},
    # Sin plazo: se crean en el sync al vincular el control; aquí solo se encienden o apagan.
    TipoAlerta.LICENCIA_EN_CONTROL.value: {"dias": 0, "habiles": False},
    TipoAlerta.RECETA_EN_CONTROL.value: {"dias": 0, "habiles": False},
    TipoAlerta.PACIENTE_PENDIENTE_FOLIO.value: {"dias": 0, "habiles": False},
    # Sin plazo: la crea el sync de citas; aquí solo se enciende o apaga.
    TipoAlerta.INASISTENCIA.value: {"dias": 0, "habiles": False},
    TipoAlerta.POSIBLE_ENCUADRE.value: {"dias": 0, "habiles": False},
    # "dias" = cuántos días hacia adelante se revisan las citas agendadas.
    TipoAlerta.CITA_FUERA_DE_ODA.value: {"dias": 30, "habiles": False},
    # El mismo día del plazo (D10): Sasha envía los insumos al EPTista esa mañana.
    TipoAlerta.PLAZO_INSUMOS_EPT.value: {"dias": 0, "habiles": False},
    # QA-010: "dias" = días corridos desde la fecha de envío del caso EPT (o la del caso) para
    # solicitar la RECA; solo pacientes ISL.
    TipoAlerta.RECA_POR_SOLICITAR.value: {"dias": 15, "habiles": False},
    # QA-010: "dias" = días corridos desde la fecha del caso para remitirlo a ISL.
    TipoAlerta.PENDIENTE_REMITIR_ISL.value: {"dias": 7, "habiles": False},
    # QA-010a (25-11): "dias" = días de licencia acumulados (sin solapar) del ingreso. 90 según
    # el documento QA del 25-11 (el 23-11 se habló de 45): se cambia en la configuración.
    TipoAlerta.LICENCIA_SIN_REINTEGRO.value: {"dias": 90, "habiles": False},
    # Sin plazo: la crea el sync al vincular el control; aquí solo se enciende o apaga.
    TipoAlerta.PROYECCION_REINTEGRO.value: {"dias": 0, "habiles": False},
}


def _cargar_alertas_activas(db: Session) -> set[tuple]:
    """Devuelve el set de (caso_id, tipo, plazo_objetivo_date) con alertas pendiente o leída."""
    filas = db.execute(
        select(AlertaNotif.caso_id, AlertaNotif.tipo, AlertaNotif.plazo_objetivo).where(
            AlertaNotif.estado.in_([EstadoAlerta.PENDIENTE.value, EstadoAlerta.LEIDA.value])
        )
    ).all()
    resultado = set()
    for fila in filas:
        plazo = fila.plazo_objetivo
        if hasattr(plazo, "date"):
            # DD-E: plazo_objetivo se persiste en UTC (medianoche). Si la sesión de BD
            # no está en UTC, el driver puede devolver el datetime con tzinfo local, y
            # `.date()` extraería la fecha local en vez de la UTC (desfase de un día que
            # rompe la idempotencia de RN-4 — ver bug de duplicados en alerta_notif).
            plazo = plazo.astimezone(timezone.utc).date()
        resultado.add((fila.caso_id, fila.tipo, plazo))
    return resultado


def _resolver_usuario(ingreso_id: int | None, db: Session) -> int | None:
    """Resuelve el usuario_id destinatario de una alerta del ingreso.

    Hoy siempre devuelve None: la alerta va al panel general. No usar
    ``Ingreso.profesional_id``: es un id del catálogo ``profesional``, no de
    ``usuario``, y asignaba la alerta a quien tuviera ese mismo id de usuario.
    Punto único para la regla de P8 cuando exista un vínculo profesional↔usuario.
    """
    return None


def _construir_hitos_oda(db: Session, ventanas: dict[str, dict] | None = None) -> list[HitoPlazos]:
    """Construye HitoPlazos desde la tabla oda (EPIC-01) via ORM.

    Filtra por vigente=True, fecha_vencimiento IS NOT NULL e ingreso activo: la ODA de un
    paciente cerrado o derivado no necesita renovarse (QA-004).
    Destinatario: ver _resolver_usuario (hoy None, panel general).
    """
    from app.domain.enums import EstadoCaso
    from app.models.ingreso import Ingreso
    from app.models.oda import Oda  # local import para evitar ciclos

    ventana = (ventanas or VENTANAS_DEFAULT)[TipoAlerta.ODA_POR_VENCER.value]
    if not ventana.get("activo", True):
        return []
    filas = db.scalars(
        select(Oda)
        .join(Ingreso, Oda.ingreso_id == Ingreso.id)
        .where(
            Oda.vigente == True,  # noqa: E712
            Oda.fecha_vencimiento.isnot(None),
            Ingreso.estado == EstadoCaso.ACTIVO.value,
        )
    ).all()
    hitos = []
    for oda in filas:
        usuario_id = _resolver_usuario(oda.ingreso_id, db)
        hitos.append(
            HitoPlazos(
                tipo=TipoAlerta.ODA_POR_VENCER.value,
                caso_id=oda.id,
                caso_tipo="oda",
                usuario_id=usuario_id,
                plazo_objetivo=oda.fecha_vencimiento,
                ventana_dias=ventana["dias"],
                usar_dias_habiles=ventana["habiles"],
            )
        )
    return hitos


def _construir_hitos_licencias(db: Session, ventanas: dict[str, dict] | None = None) -> list[HitoPlazos]:
    """Construye HitoPlazos desde la tabla licencia_medica (EPIC-07) via ORM.

    Filtra anulada=False y fin_reposo IS NOT NULL.
    Destinatario: ver _resolver_usuario (hoy None, panel general).
    """
    from app.models.licencia import LicenciaMedica  # local import
    from app.services.alertas_cierre import ids_ingresos_cerrados  # local import

    ventana = (ventanas or VENTANAS_DEFAULT)[TipoAlerta.VENCIMIENTO_LICENCIA.value]
    if not ventana.get("activo", True):
        return []
    cerrados = ids_ingresos_cerrados(db)  # QA-011: un caso cerrado no genera alertas
    filas = db.scalars(
        select(LicenciaMedica).where(
            LicenciaMedica.anulada == False,  # noqa: E712
            LicenciaMedica.fin_reposo.isnot(None),
        )
    ).all()
    hitos = []
    for lm in filas:
        if lm.ingreso_id in cerrados:
            continue
        usuario_id = _resolver_usuario(lm.ingreso_id, db)
        hitos.append(
            HitoPlazos(
                tipo=TipoAlerta.VENCIMIENTO_LICENCIA.value,
                caso_id=lm.id,
                caso_tipo="licencia",
                usuario_id=usuario_id,
                plazo_objetivo=lm.fin_reposo,
                ventana_dias=ventana["dias"],
                usar_dias_habiles=ventana["habiles"],
            )
        )
    return hitos


def _construir_hitos_ept(
    db: Session, ventanas: dict[str, dict] | None = None, caso_ept_id: int | None = None
) -> list[HitoPlazos]:
    """Construye HitoPlazos desde plazo_ept JOIN caso_ept (EPIC-03) via ORM.

    QA-005: mientras no haya ``fecha_envio``, con ambos plazos cargados la alerta rige del
    plazo del informe (día 18 posterior al ingreso) al plazo del portal ISL (día 20), días
    corridos; ambas alertas (informe e ISL) comparten ese rango. La configuración de alertas
    solo las enciende o apaga. Con un plazo registrado en el envío no se genera nada.
    Si falta alguno de los dos plazos (casos antiguos) se mantiene la ventana configurada.
    Destinatario: ver _resolver_usuario, vía CasoEpt.ingreso_id (hoy None).
    ``caso_ept_id`` limita los hitos a un caso (QA-009: alertas al guardar el caso).
    """
    from app.domain.enums_ept import EstadoEpt  # local import
    from app.models.ept import CasoEpt, PlazoEpt  # local import
    from app.services.alertas_cierre import ids_ingresos_cerrados  # local import

    cerrados = ids_ingresos_cerrados(db)  # QA-011: un caso cerrado no genera alertas
    v_ept = (ventanas or VENTANAS_DEFAULT)[TipoAlerta.PLAZO_EPT.value]
    v_isl = (ventanas or VENTANAS_DEFAULT)[TipoAlerta.PLAZO_ISL.value]

    consulta = select(PlazoEpt).where(PlazoEpt.fecha_envio.is_(None))
    if caso_ept_id is not None:
        consulta = consulta.where(PlazoEpt.caso_ept_id == caso_ept_id)
    filas = db.scalars(consulta).all()
    hitos: list[HitoPlazos] = []
    for plazo_ept in filas:
        caso = db.get(CasoEpt, plazo_ept.caso_ept_id)
        if caso is None or caso.ingreso_id in cerrados:
            continue
        if caso.estado != EstadoEpt.ABIERTO.value:  # QA 09-12: caso EPT cerrado, sin alertas
            continue
        usuario_id = _resolver_usuario(caso.ingreso_id, db)
        informe, isl = plazo_ept.plazo_informe_ept, plazo_ept.plazo_portal_isl
        if not caso.aplica_portal_efectivo:  # Q-023g: sin portal no hay alerta de portal
            isl = None
        rango = {"desde": informe, "hasta": isl} if informe and isl and informe < isl else {}
        for campo_date, tipo, ventana in [
            (informe, TipoAlerta.PLAZO_EPT.value, v_ept),
            (isl, TipoAlerta.PLAZO_ISL.value, v_isl),
        ]:
            if campo_date is None or not ventana.get("activo", True):
                continue
            hitos.append(
                HitoPlazos(
                    tipo=tipo,
                    caso_id=plazo_ept.id,
                    caso_tipo="ept",
                    usuario_id=usuario_id,
                    plazo_objetivo=campo_date,
                    ventana_dias=ventana["dias"],
                    usar_dias_habiles=ventana["habiles"],
                    **rango,
                )
            )
    hitos.extend(_construir_hitos_insumos_ept(db, ventanas, caso_ept_id))
    return hitos


def _construir_hitos_insumos_ept(
    db: Session, ventanas: dict[str, dict] | None = None, caso_ept_id: int | None = None
) -> list[HitoPlazos]:
    """Plazo de insumos de la empresa (proceso EPT, CEPA-031): alerta el mismo día (D10).

    El empleador entrega ese día los documentos que el CEPA envía al EPTista para el
    informe. Una alerta por caso y fecha (caso_tipo 'caso_ept': abre el caso); solo
    casos abiertos.
    """
    from app.domain.enums_ept import EstadoEpt
    from app.models.ept import CasoEpt, ProcesoEpt  # local import
    from app.services.alertas_cierre import ids_ingresos_cerrados  # local import

    ventana = (ventanas or VENTANAS_DEFAULT).get(
        TipoAlerta.PLAZO_INSUMOS_EPT.value, VENTANAS_DEFAULT[TipoAlerta.PLAZO_INSUMOS_EPT.value]
    )
    if not ventana.get("activo", True):
        return []
    consulta = (
        select(ProcesoEpt.caso_ept_id, ProcesoEpt.plazo_insumos_empresa, CasoEpt.ingreso_id)
        .join(CasoEpt, CasoEpt.id == ProcesoEpt.caso_ept_id)
        .where(ProcesoEpt.plazo_insumos_empresa.is_not(None), CasoEpt.estado == EstadoEpt.ABIERTO.value)
    )
    if caso_ept_id is not None:
        consulta = consulta.where(ProcesoEpt.caso_ept_id == caso_ept_id)
    filas = db.execute(consulta).all()
    cerrados = ids_ingresos_cerrados(db)  # QA-011: un caso cerrado no genera alertas
    return [
        HitoPlazos(
            tipo=TipoAlerta.PLAZO_INSUMOS_EPT.value,
            caso_id=caso_id,
            caso_tipo="caso_ept",
            usuario_id=_resolver_usuario(ingreso_id, db),
            plazo_objetivo=plazo,
            ventana_dias=ventana["dias"],
            usar_dias_habiles=ventana["habiles"],
        )
        for caso_id, plazo, ingreso_id in filas
        if ingreso_id not in cerrados
    ]


def _construir_hitos_consentimiento(db: Session, ventanas: dict[str, dict] | None = None) -> list[HitoPlazos]:
    """Construye HitoPlazos para consentimientos no firmados (EPIC-01) via ORM.

    Un consentimiento con estado != FIRMADO genera alerta permanente hasta
    que se firme.  El plazo_objetivo es la fecha de creación del consentimiento
    (ya vencido → dias_restantes=0 → siempre dentro de la ventana de 30 días).
    Destinatario: ver _resolver_usuario (hoy None, panel general).
    """
    from app.domain.enums import EstadoConsentimiento
    from app.models.consentimiento import Consentimiento  # local import
    from app.services.alertas_cierre import ids_ingresos_cerrados  # local import

    ventana = (ventanas or VENTANAS_DEFAULT)[TipoAlerta.CONSENTIMIENTO_PENDIENTE.value]
    if not ventana.get("activo", True):
        return []
    cerrados = ids_ingresos_cerrados(db)  # QA-011: un caso cerrado no genera alertas
    filas = db.scalars(
        select(Consentimiento).where(
            Consentimiento.estado != EstadoConsentimiento.FIRMADO.value
        )
    ).all()
    hitos = []
    for c in filas:
        if c.ingreso_id in cerrados:
            continue
        usuario_id = _resolver_usuario(c.ingreso_id, db)
        # plazo_objetivo = fecha de creación del consentimiento (dias_restantes <= 0
        # → siempre dentro de la ventana de 30 días, que es la intención del tipo)
        plazo = c.created_at.date() if hasattr(c.created_at, "date") else date.today()
        hitos.append(
            HitoPlazos(
                tipo=TipoAlerta.CONSENTIMIENTO_PENDIENTE.value,
                caso_id=c.ingreso_id,
                caso_tipo="ingreso",
                usuario_id=usuario_id,
                plazo_objetivo=plazo,
                ventana_dias=ventana["dias"],
                usar_dias_habiles=ventana["habiles"],
            )
        )
    return hitos


def _construir_hitos_control_medico(
    db: Session, ventanas: dict[str, dict] | None = None, hoy: date | None = None
) -> list[HitoPlazos]:
    """Construye HitoPlazos para controles médicos próximos sin agendar (EPIC-06) via ORM.

    Toma el último control de cada ingreso activo (mayor fecha_control; el id desempata) y
    exige proximo_control. Misma regla que la lista de trabajo de agendamiento:
      - en controles de origen CEPA, proximo_agendado = TRUE excluye (el flag lo mantiene
        la encargada);
      - en los de origen SALUTEM el flag no manda;
      - se excluye a todo paciente con hora vigente en SALUTEM, sea cual sea el origen.
    caso_tipo="control_medico" (caso_id=control.id). Destinatario: ver _resolver_usuario (hoy None).
    """
    from app.agendamiento.salutem import pacientes_con_hora_vigente  # local import
    from app.domain.enums import EstadoCaso
    from app.models.control_medico import ControlMedico  # local import
    from app.models.ingreso import Ingreso  # local import
    from app.services.salutem_sync.controles import ORIGEN as ORIGEN_SALUTEM  # local import

    ventana = (ventanas or VENTANAS_DEFAULT)[TipoAlerta.CONTROL_MEDICO.value]
    if not ventana.get("activo", True):
        return []
    hoy = hoy or date.today()

    # Último control por ingreso activo, portable (sin DISTINCT ON): MAX(fecha_control) y
    # desempate por id en Python.
    ultima = (
        select(ControlMedico.ingreso_id, func.max(ControlMedico.fecha_control).label("max_fc"))
        .group_by(ControlMedico.ingreso_id)
        .subquery("ultima")
    )
    filas = db.execute(
        select(ControlMedico, Ingreso.paciente_id)
        .join(
            ultima,
            (ControlMedico.ingreso_id == ultima.c.ingreso_id)
            & (ControlMedico.fecha_control == ultima.c.max_fc),
        )
        .join(Ingreso, Ingreso.id == ControlMedico.ingreso_id)
        .where(Ingreso.estado == EstadoCaso.ACTIVO.value)
    ).all()

    latest_by_ingreso: dict[int, tuple[ControlMedico, int]] = {}
    for cm, paciente_id in filas:
        existing = latest_by_ingreso.get(cm.ingreso_id)
        if existing is None or cm.id > existing[0].id:
            latest_by_ingreso[cm.ingreso_id] = (cm, paciente_id)

    candidatos = [
        (cm, pid)
        for cm, pid in latest_by_ingreso.values()
        if cm.proximo_control is not None
        and (cm.origen == ORIGEN_SALUTEM or not cm.proximo_agendado)
    ]
    con_hora = pacientes_con_hora_vigente(db, {pid for _, pid in candidatos}, hoy)

    hitos = []
    for cm, pid in candidatos:
        if pid in con_hora:
            continue
        hitos.append(
            HitoPlazos(
                tipo=TipoAlerta.CONTROL_MEDICO.value,
                caso_id=cm.id,
                caso_tipo="control_medico",  # F6: tipo correcto
                usuario_id=_resolver_usuario(cm.ingreso_id, db),
                plazo_objetivo=cm.proximo_control,
                ventana_dias=ventana["dias"],
                usar_dias_habiles=ventana["habiles"],
            )
        )
    return hitos


def _construir_hitos_receta(db: Session, ventanas: dict[str, dict] | None = None) -> list[HitoPlazos]:
    """Construye HitoPlazos para recetas por renovar (EPIC-02) via ORM.

    Filtra: fecha_revision IS NOT NULL AND fecha_envio IS NULL.
    El hito representa la receta que necesita ser enviada antes de su fecha de revisión.
    Destinatario: ver _resolver_usuario, vía reg_farmacologico → ingreso_id (hoy None).
    """
    from app.models.farmacos import Receta, RegistroFarmacologico  # local import
    from app.services.alertas_cierre import ids_ingresos_cerrados  # local import

    ventana = (ventanas or VENTANAS_DEFAULT)[TipoAlerta.RECETA_POR_RENOVAR.value]
    if not ventana.get("activo", True):
        return []
    cerrados = ids_ingresos_cerrados(db)  # QA-011: un caso cerrado no genera alertas
    filas = db.scalars(
        select(Receta).where(
            Receta.fecha_revision.isnot(None),
            Receta.fecha_envio.is_(None),
        )
    ).all()
    hitos = []
    for receta in filas:
        # Resolver ingreso_id a través del registro farmacológico
        reg = db.get(RegistroFarmacologico, receta.registro_id)
        ingreso_id = reg.ingreso_id if reg else None
        if ingreso_id in cerrados:
            continue
        usuario_id = _resolver_usuario(ingreso_id, db)
        hitos.append(
            HitoPlazos(
                tipo=TipoAlerta.RECETA_POR_RENOVAR.value,
                caso_id=receta.id,
                caso_tipo="receta",
                usuario_id=usuario_id,
                plazo_objetivo=receta.fecha_revision,
                ventana_dias=ventana["dias"],
                usar_dias_habiles=ventana["habiles"],
            )
        )
    return hitos


def _construir_alertas_gaf(
    db: Session, ventanas: dict[str, dict], alertas_activas: set[tuple]
) -> list[ResultadoAlerta]:
    """Alerta de licencia con tramo de GAF en o bajo el umbral configurado (CEPA-075).

    No es un plazo: la licencia alerta mientras su tramo esté en o bajo el umbral
    (``hasta`` del tramo ≤ ``dias`` de la configuración). Si solo tiene el entero anterior a
    D18, se usa el tramo que lo contiene. Una alerta activa por licencia (RN-4): la clave de
    idempotencia usa ``inicio_reposo`` como fecha fija de la licencia.
    Destinatario: ver _resolver_usuario (hoy None, panel general).
    """
    from app.domain.gaf import tramo_que_contiene
    from app.models.licencia import LicenciaMedica  # local import
    from app.services.alertas_cierre import ids_ingresos_cerrados
    from app.services.gaf_tramos import cargar_tramos

    config = ventanas.get(TipoAlerta.GAF_LICENCIA.value)
    if not config or not config.get("activo", False):
        return []
    umbral = config["dias"]
    tramos = cargar_tramos(db)
    por_etiqueta = {t.etiqueta: t for t in tramos}
    cerrados = ids_ingresos_cerrados(db)  # QA-011: un caso cerrado no genera alertas

    filas = db.scalars(
        select(LicenciaMedica).where(
            LicenciaMedica.anulada == false(),
            or_(LicenciaMedica.eeag_gaf_tramo.isnot(None), LicenciaMedica.eeag_gaf.isnot(None)),
        )
    ).all()
    resultados = []
    for lm in filas:
        if lm.ingreso_id in cerrados:
            continue
        tramo = por_etiqueta.get(lm.eeag_gaf_tramo) if lm.eeag_gaf_tramo else None
        if tramo is None and lm.eeag_gaf_tramo is None:
            tramo = tramo_que_contiene(lm.eeag_gaf, tramos)
        if tramo is None or tramo.hasta > umbral:
            continue
        clave = (lm.id, TipoAlerta.GAF_LICENCIA.value, lm.inicio_reposo)
        if clave in alertas_activas:
            continue
        resultados.append(
            ResultadoAlerta(
                tipo=TipoAlerta.GAF_LICENCIA.value,
                caso_id=lm.id,
                caso_tipo="licencia",
                usuario_id=_resolver_usuario(lm.ingreso_id, db),
                plazo_objetivo=lm.inicio_reposo,
                ventana_dias=umbral,
            )
        )
    return resultados


def _persistir_resultados(db: Session, resultados: list[ResultadoAlerta]) -> None:
    """Agrega a la sesión una alerta pendiente por resultado (sin commit)."""
    for r in resultados:
        db.add(
            AlertaNotif(
                tipo=r.tipo,
                estado=EstadoAlerta.PENDIENTE.value,
                caso_id=r.caso_id,
                caso_tipo=r.caso_tipo,
                usuario_id=r.usuario_id,
                plazo_objetivo=datetime.combine(
                    r.plazo_objetivo, datetime.min.time()
                ).replace(tzinfo=timezone.utc),
                ventana_dias=r.ventana_dias,
                email_enviado=False,
            )
        )


def _fecha_utc(valor) -> date | None:
    """plazo_objetivo persistido (datetime UTC) como date; ver DD-E en _cargar_alertas_activas."""
    if valor is None:
        return None
    if hasattr(valor, "date"):
        if valor.tzinfo is not None:
            valor = valor.astimezone(timezone.utc)
        return valor.date()
    return valor


def sincronizar_alertas_caso_ept(
    db: Session, caso_ept_id: int, *, actor: str = "sistema", hoy: date | None = None
) -> int:
    """Genera y actualiza en el momento las alertas de UN caso EPT (QA-009).

    El job diario (07:00, días hábiles) sigue siendo la fuente general; esto evita que un
    plazo registrado hoy espere al día siguiente. Reutiliza los hitos y el motor del job:
      1. Resuelve las alertas abiertas del caso cuyo plazo ya no coincide con la fecha
         vigente (plazo editado, borrado o informe enviado).
      2. Evalúa los hitos del caso y crea las que correspondan, respetando la
         idempotencia (caso_id, tipo, plazo_objetivo) del job.
    No hace commit: lo hace el request que guarda el caso. Devuelve las alertas creadas.
    """
    from app.audit.service import record_audit
    from app.models.ept import CasoEpt, PlazoEpt, ProcesoEpt
    from app.services.config_alertas import cargar_festivos, cargar_ventanas

    caso = db.get(CasoEpt, caso_ept_id)
    if caso is None:
        return 0
    hoy = hoy or date.today()
    plazo = db.scalars(select(PlazoEpt).where(PlazoEpt.caso_ept_id == caso_ept_id)).first()
    proceso = db.scalars(select(ProcesoEpt).where(ProcesoEpt.caso_ept_id == caso_ept_id)).first()

    # Fecha vigente de cada alerta del caso: (caso_tipo, caso_id, tipo) -> fecha o None.
    vigentes: dict[tuple[str, int, str], date | None] = {
        ("caso_ept", caso.id, TipoAlerta.PLAZO_INSUMOS_EPT.value): (
            proceso.plazo_insumos_empresa if proceso else None
        ),
    }
    if plazo is not None:
        enviado = plazo.fecha_envio is not None
        vigentes[("ept", plazo.id, TipoAlerta.PLAZO_EPT.value)] = (
            None if enviado else plazo.plazo_informe_ept
        )
        vigentes[("ept", plazo.id, TipoAlerta.PLAZO_ISL.value)] = (
            None if enviado or not caso.aplica_portal_efectivo else plazo.plazo_portal_isl
        )
    condiciones = [
        (AlertaNotif.caso_tipo == ct) & (AlertaNotif.caso_id == cid) & (AlertaNotif.tipo == t)
        for ct, cid, t in vigentes
    ]
    abiertas = db.scalars(
        select(AlertaNotif).where(
            AlertaNotif.estado != EstadoAlerta.RESUELTA.value, or_(*condiciones)
        )
    ).all()
    for alerta in abiertas:
        vigente = vigentes.get((alerta.caso_tipo, alerta.caso_id, alerta.tipo))
        if vigente != _fecha_utc(alerta.plazo_objetivo):
            alerta.estado = EstadoAlerta.RESUELTA.value
            alerta.resuelta_en = datetime.now(timezone.utc)
    db.flush()

    hitos = _construir_hitos_ept(db, cargar_ventanas(db), caso_ept_id=caso.id)
    resultados = evaluar_plazos(
        hitos,
        hoy=hoy,
        alertas_activas=_cargar_alertas_activas(db),
        festivos=cargar_festivos(db),
    )
    _persistir_resultados(db, resultados)
    if resultados:
        record_audit(
            db,
            actor=actor,
            action="CREATE",
            entity="alerta_notif",
            entity_id=f"caso_ept:{caso.id}:{len(resultados)}",
        )
    db.flush()
    return len(resultados)


def ejecutar_job_alertas(
    db: Session, *, actor: str = "sistema", hoy: date | None = None
) -> int:
    """Job principal de revisión de plazos.

    Construye todos los hitos de dominio, evalúa plazos y persiste las alertas nuevas.
    Devuelve el número de alertas generadas en esta ejecución.
    Registra auditoría ANTES del commit (DD-B / RN-8 / CA-8).
    Lee ventanas y festivos de la BD en cada ejecución (COMP-2609-07).
    """
    from app.audit.service import record_audit
    from app.services.config_alertas import cargar_festivos, cargar_ventanas

    hoy = hoy or date.today()
    ventanas = cargar_ventanas(db)
    festivos = cargar_festivos(db)

    from app.services.alertas_citas import resolver_alertas_con_hora

    resueltas = resolver_alertas_con_hora(db, hoy, actor)

    from app.services.cobertura_oda import alertar_citas_fuera_de_oda

    fuera_de_oda, resueltas_oda = alertar_citas_fuera_de_oda(db, hoy, ventanas, actor)
    resueltas += resueltas_oda

    from app.services.alertas_reca import alertar_reca_por_solicitar

    reca_por_solicitar, resueltas_reca = alertar_reca_por_solicitar(db, hoy, ventanas, actor)
    resueltas += resueltas_reca

    from app.services.alertas_remitir_isl import alertar_pendiente_remitir_isl

    remitir_isl, resueltas_isl = alertar_pendiente_remitir_isl(db, hoy, ventanas, actor)
    resueltas += resueltas_isl
    reca_por_solicitar += remitir_isl

    from app.services.alertas_licencia_reintegro import alertar_licencia_sin_reintegro

    sin_reintegro, resueltas_lsr = alertar_licencia_sin_reintegro(db, hoy, ventanas, actor)
    resueltas += resueltas_lsr
    reca_por_solicitar += sin_reintegro

    hitos: list[HitoPlazos] = []
    hitos.extend(_construir_hitos_oda(db, ventanas))
    hitos.extend(_construir_hitos_licencias(db, ventanas))
    hitos.extend(_construir_hitos_ept(db, ventanas))
    hitos.extend(_construir_hitos_consentimiento(db, ventanas))
    hitos.extend(_construir_hitos_control_medico(db, ventanas, hoy))
    hitos.extend(_construir_hitos_receta(db, ventanas))

    alertas_activas = _cargar_alertas_activas(db)
    resultados = evaluar_plazos(
        hitos, hoy=hoy, alertas_activas=alertas_activas, festivos=festivos
    )
    resultados.extend(_construir_alertas_gaf(db, ventanas, alertas_activas))

    _persistir_resultados(db, resultados)

    if resultados:
        # DD-B: registrar auditoría ANTES del commit
        record_audit(
            db,
            actor=actor,
            action="CREATE",
            entity="alerta_notif",
            entity_id=f"job:{len(resultados)}",
        )
    if resultados or resueltas or fuera_de_oda or reca_por_solicitar:
        # Las resoluciones por hora vigente solo se flushean: sin alertas nuevas igual hay que persistirlas.
        db.commit()

    return len(resultados) + fuera_de_oda + reca_por_solicitar


def enviar_correos_alertas(
    db: Session,
    *,
    sender,
    actor: str = "sistema",
) -> dict:
    """Recorre las alertas pendientes de envío y envía correo a cada destinatario.

    Filtra email_enviado=False para evitar duplicados (CA-4, TC-102-04).
    Actualiza email_enviado=True solo si el envío fue exitoso.
    Cuando smtp_host está vacío (sin configuración SMTP), retorna early sin
    marcar email_enviado (DD-C).
    Devuelve dict con ``enviados`` y ``omitidas`` (sin usuario o sin email).
    DD-B: auditoría ANTES del commit.
    """
    from app.audit.service import record_audit
    from app.services.email_sender import enviar_alerta

    alertas_pendientes = db.scalars(
        select(AlertaNotif).where(
            AlertaNotif.email_enviado == False,  # noqa: E712
            AlertaNotif.estado.in_(["pendiente", "leida"]),
        )
    ).all()

    enviados = 0
    omitidas = 0

    for alerta in alertas_pendientes:
        # Resolver correo del usuario via ORM (DD-C). COR-02: sin usuario, los destinatarios
        # configurados para el tipo de alerta.
        correos: list[str] = []
        if alerta.usuario_id is not None:
            from app.models.usuario import Usuario
            usuario = db.get(Usuario, alerta.usuario_id)
            if usuario is not None and usuario.email:
                correos = [usuario.email]
        else:
            from app.services.alerta_destinatarios import correos_de_tipo

            correos = correos_de_tipo(db, alerta.tipo)

        if not correos:
            omitidas += 1
            continue

        plazo_str = str(
            alerta.plazo_objetivo.date()
            if hasattr(alerta.plazo_objetivo, "date")
            else alerta.plazo_objetivo
        )
        resultados = [
            enviar_alerta(
                sender=sender,
                to_email=correo,
                tipo_alerta=alerta.tipo,
                caso_tipo=alerta.caso_tipo,
                caso_id=alerta.caso_id,
                plazo_str=plazo_str,
            )
            for correo in correos
        ]
        ok = any(resultados)
        if ok:
            alerta.email_enviado = True
            enviados += 1
        else:
            omitidas += 1

    if enviados:
        # DD-B: auditoría ANTES del commit
        record_audit(
            db,
            actor=actor,
            action="UPDATE",
            entity="alerta_notif",
            entity_id=f"email:{enviados}",
        )
        db.commit()

    return {"enviados": enviados, "omitidas": omitidas}
