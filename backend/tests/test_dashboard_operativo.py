"""Dashboard operativo: atenciones desde la copia de SALUTEM + pendientes de gestión."""
from datetime import date, datetime, timedelta, timezone

import pytest

from app.models.alertas import AlertaNotif
from app.models.ingreso import Ingreso
from app.models.licencia import LicenciaMedica
from app.models.oda import Oda
from app.models.paciente import Paciente
from app.models.salutem_copia import SalutemCita
from app.services.dashboard_operativo import PeriodoInvalido, resumen_operativo

HOY = date(2026, 10, 16)  # viernes
_AHORA = datetime(2026, 10, 16, 12, tzinfo=timezone.utc)

_ING = dict(
    folio_manual=True,
    tipo_derivacion="DIAT",
    tipo_ingreso="convenio",
    modelo_tratamiento="ambulatorio",
    diagnostico="Test",
)


def _cita(cita_id: int, fecha: date, estado: int, **contenido) -> SalutemCita:
    return SalutemCita(
        cita_id=cita_id,
        persona_id=1,
        fecha_cita=fecha,
        estado_id=estado,
        contenido=contenido,
        hash_contenido="x" * 64,
        visto_primera_vez=_AHORA,
        visto_ultima_vez=_AHORA,
        cambiado_en=_AHORA,
    )


def _licencia(ingreso_id: int, inicio: date, termino: date, **extra) -> LicenciaMedica:
    return LicenciaMedica(
        ingreso_id=ingreso_id, tipo_lm="1", tipo_reposo="total", cantidad_dias=10,
        origen="sistema", fecha_inicio=inicio, fecha_termino=termino, fecha_emision=inicio,
        inicio_reposo=inicio, fin_reposo=termino, diagnostico="Test", **extra,
    )


@pytest.fixture
def datos(db_session):
    pac = Paciente(rut="11111111-1", nombre="Pac", sexo="F", edad=30, region="Maule")
    borrador = Paciente(nombre="Borrador", estado_registro="pendiente_folio", origen="SALUTEM")
    db_session.add_all([pac, borrador])
    db_session.flush()

    activo = Ingreso(**_ING, paciente_id=pac.id, folio="F-OP-1", programa="DIAT",
                     fecha_ingreso=HOY - timedelta(days=5))
    viejo = Ingreso(**_ING, paciente_id=pac.id, folio="F-OP-2", programa="DIEP",
                    fecha_ingreso=HOY - timedelta(days=200))
    cerrado = Ingreso(**_ING, paciente_id=pac.id, folio="F-OP-3", programa="DIAT",
                      fecha_ingreso=HOY - timedelta(days=90), estado="cerrado",
                      fecha_alta=HOY - timedelta(days=3))
    db_session.add_all([activo, viejo, cerrado])
    db_session.flush()

    db_session.add_all([
        # Período: atendidas (2 psicología, 1 medicina), 1 inasistencia, 1 anulada.
        _cita(1, HOY - timedelta(days=1), 3, especialidadNombre="Psicología", profesionalNombre="Ana"),
        _cita(2, HOY - timedelta(days=2), 3, especialidadNombre="Psicología", profesionalNombre="Ana"),
        _cita(3, HOY - timedelta(days=8), 3, especialidadNombre="Medicina", profesionalNombre="Luis"),
        _cita(4, HOY - timedelta(days=3), 9),
        _cita(5, HOY - timedelta(days=4), 2),
        # Fuera del período por defecto (30 días).
        _cita(6, HOY - timedelta(days=45), 3, especialidadNombre="Psicología"),
        # Agenda próxima: 2 vigentes en 7 días, 1 anulada y 1 más lejos no cuentan.
        _cita(7, HOY, 1),
        _cita(8, HOY + timedelta(days=6), 5),
        _cita(9, HOY + timedelta(days=2), 2),
        _cita(10, HOY + timedelta(days=7), 1),
    ])
    # Cita que desapareció de SALUTEM: no cuenta.
    fantasma = _cita(11, HOY - timedelta(days=1), 3)
    fantasma.desaparecida_en = _AHORA
    db_session.add(fantasma)

    db_session.add_all([
        _licencia(activo.id, HOY - timedelta(days=2), HOY + timedelta(days=5)),  # activa, ISL pendiente
        _licencia(activo.id, HOY - timedelta(days=30), HOY - timedelta(days=20),
                  envio_isl="enviado", fecha_envio_isl=HOY - timedelta(days=19)),
        _licencia(activo.id, HOY - timedelta(days=1), HOY + timedelta(days=1), anulada=True),
        Oda(ingreso_id=activo.id, identificador="ODA-1", fecha_vencimiento=HOY - timedelta(days=1)),
        Oda(ingreso_id=activo.id, identificador="ODA-2", fecha_vencimiento=HOY + timedelta(days=10)),
        Oda(ingreso_id=activo.id, identificador="ODA-3", fecha_vencimiento=HOY + timedelta(days=40)),
        Oda(ingreso_id=cerrado.id, identificador="ODA-4", fecha_vencimiento=HOY - timedelta(days=1)),
    ])
    for tipo, estado in [("oda_por_vencer", "pendiente"), ("oda_por_vencer", "leida"),
                         ("licencia_en_control", "pendiente"), ("plazo_isl", "resuelta")]:
        db_session.add(AlertaNotif(
            tipo=tipo, estado=estado, caso_id=1, caso_tipo="oda",
            plazo_objetivo=_AHORA, ventana_dias=7, email_enviado=False,
        ))
    db_session.commit()


def test_agendadas_del_periodo_cuentan_las_citas_vigentes(db_session, datos):
    # QA-001 (QA UTalca 29-10): lo agendado se ve aunque la fecha de la cita ya haya pasado.
    db_session.add_all([
        _cita(12, HOY - timedelta(days=5), 1),
        _cita(13, HOY - timedelta(days=45), 1),  # fuera del período por defecto
    ])
    db_session.commit()

    # Cita 7 (hoy) y 12 (hace 5 días); atendidas, anuladas e inasistencias no cuentan.
    assert resumen_operativo(db_session, hoy=HOY).agendadas_periodo == 2

    # Un período que llega al futuro suma la cita 8; la 9 está anulada.
    r = resumen_operativo(db_session, fecha_hasta=HOY + timedelta(days=6), hoy=HOY)
    assert r.agendadas_periodo == 3


def test_resumen_operativo_periodo_por_defecto(db_session, datos):
    r = resumen_operativo(db_session, hoy=HOY)

    assert r.periodo_desde == HOY - timedelta(days=29)
    assert r.periodo_hasta == HOY
    assert (r.pacientes_activos, r.ingresos_periodo, r.altas_periodo) == (2, 1, 1)
    assert (r.atenciones, r.inasistencias, r.anulaciones) == (3, 1, 1)
    assert r.tasa_inasistencia == 25.0
    assert r.agendadas_proximas == 2
    assert [(c.etiqueta, c.total) for c in r.atenciones_por_especialidad] == [
        ("Psicología", 2), ("Medicina", 1),
    ]
    assert [(c.etiqueta, c.total) for c in r.atenciones_por_profesional] == [("Ana", 2), ("Luis", 1)]
    assert [(c.etiqueta, c.total) for c in r.activos_por_programa] == [("DIAT", 1), ("DIEP", 1)]

    assert (r.licencias_activas, r.licencias_pendientes_isl) == (1, 1)
    assert (r.odas_vencidas, r.odas_por_vencer) == (1, 1)
    assert r.pacientes_pendientes_folio == 1
    assert r.alertas_abiertas == 3
    assert [(c.etiqueta, c.total) for c in r.alertas_por_tipo] == [
        ("oda_por_vencer", 2), ("licencia_en_control", 1),
    ]


def test_tendencia_semanal_agrupa_por_lunes(db_session, datos):
    r = resumen_operativo(db_session, hoy=HOY)

    assert len(r.tendencia_semanal) == 8
    ultima = r.tendencia_semanal[-1]
    assert ultima.semana == date(2026, 10, 12)
    # Semana del 12-10: atendidas el 14 y 15, inasistencia el 13.
    assert (ultima.atendidas, ultima.inasistencias) == (2, 1)
    anterior = r.tendencia_semanal[-2]
    assert (anterior.semana, anterior.atendidas, anterior.inasistencias) == (date(2026, 10, 5), 1, 0)


def test_periodo_explicito_y_sin_datos(db_session, datos):
    r = resumen_operativo(db_session, date(2026, 1, 1), date(2026, 1, 31), hoy=HOY)
    assert (r.atenciones, r.inasistencias, r.ingresos_periodo) == (0, 0, 0)
    assert r.tasa_inasistencia is None
    assert r.atenciones_por_especialidad == []


def test_endpoint_operativo(as_auditor, datos):
    resp = as_auditor.get("/api/v1/dashboard/operativo")
    assert resp.status_code == 200
    body = resp.json()
    assert {"atenciones", "tendencia_semanal", "alertas_por_tipo"} <= body.keys()


def test_endpoint_operativo_rango_invalido(as_coordinacion):
    resp = as_coordinacion.get(
        "/api/v1/dashboard/operativo", params={"fecha_desde": "2026-02-01", "fecha_hasta": "2026-01-01"}
    )
    assert resp.status_code == 422


def test_endpoint_operativo_sin_token(client):
    assert client.get("/api/v1/dashboard/operativo").status_code == 401


def test_desde_futuro_sin_hasta_es_periodo_invertido(db_session):
    # "hasta" toma hoy por defecto: un "desde" posterior deja el período invertido.
    with pytest.raises(PeriodoInvalido):
        resumen_operativo(db_session, fecha_desde=HOY + timedelta(days=10), hoy=HOY)


def test_endpoint_desde_futuro_sin_hasta_422(as_coordinacion):
    resp = as_coordinacion.get("/api/v1/dashboard/operativo", params={"fecha_desde": "2999-01-01"})
    assert resp.status_code == 422
    assert "invertido" in resp.json()["detail"]


def test_tendencia_cubre_periodos_largos_con_tope(db_session, datos):
    # 90 días → 14 semanas (del lunes de "desde" al lunes de "hasta").
    r = resumen_operativo(db_session, HOY - timedelta(days=89), HOY, hoy=HOY)
    assert len(r.tendencia_semanal) == 14
    assert r.tendencia_semanal[0].semana == date(2026, 7, 13)
    assert r.tendencia_semanal[-1].semana == date(2026, 10, 12)
    # Un año → tope de 26 semanas, las últimas.
    r = resumen_operativo(db_session, HOY - timedelta(days=365), HOY, hoy=HOY)
    assert len(r.tendencia_semanal) == 26
    assert r.tendencia_semanal[-1].semana == date(2026, 10, 12)


# ── Q-016 / Q-017: detalle de cada tarjeta ───────────────────────────────────
from app.services.dashboard_detalle import Indicador, detalle_indicador  # noqa: E402


@pytest.mark.parametrize(
    ("indicador", "campo"),
    [
        (Indicador.ATENCIONES, "atenciones"),
        (Indicador.INASISTENCIAS, "inasistencias"),
        (Indicador.ANULACIONES, "anulaciones"),
        (Indicador.AGENDADAS, "agendadas_periodo"),
        (Indicador.AGENDA_PROXIMA, "agendadas_proximas"),
        (Indicador.INGRESOS, "ingresos_periodo"),
        (Indicador.CONTROLES, "controles_periodo"),
        (Indicador.CASOS_ACTIVOS, "pacientes_activos"),
        (Indicador.LICENCIAS_VIGENTES, "licencias_activas"),
        (Indicador.LICENCIAS_SIN_ISL, "licencias_pendientes_isl"),
        (Indicador.ODAS_VENCIDAS, "odas_vencidas"),
        (Indicador.ODAS_POR_VENCER, "odas_por_vencer"),
        (Indicador.SIN_FOLIO, "pacientes_pendientes_folio"),
        (Indicador.EPT_ABIERTOS, "ept_abiertos"),
    ],
)
def test_detalle_cuenta_lo_mismo_que_la_tarjeta(db_session, datos, indicador, campo):
    resumen = resumen_operativo(db_session, hoy=HOY)
    detalle = detalle_indicador(db_session, indicador, hoy=HOY)
    assert len(detalle.filas) == getattr(resumen, campo)
    assert detalle.periodo_desde == resumen.periodo_desde


def test_detalle_atenciones_cruza_con_el_paciente_del_sige(db_session, datos):
    pac = db_session.query(Paciente).filter_by(rut="11111111-1").one()
    pac.salutem_persona_id = 1
    db_session.commit()
    d = detalle_indicador(db_session, Indicador.ATENCIONES, hoy=HOY)
    assert {f.paciente_id for f in d.filas} == {pac.id}
    assert d.filas[0].fecha == HOY - timedelta(days=1)  # la más reciente primero
    assert d.filas[0].detalle == "Psicología · Ana"


def test_detalle_respeta_el_periodo_elegido(db_session, datos):
    d = detalle_indicador(
        db_session, Indicador.ATENCIONES, HOY - timedelta(days=2), HOY - timedelta(days=1), hoy=HOY
    )
    assert len(d.filas) == 2
    assert d.filas[0].nombre == "Persona SALUTEM 1"  # sin paciente en el SIGE


def test_detalle_licencias_vigentes_lista_al_paciente(db_session, datos):
    d = detalle_indicador(db_session, Indicador.LICENCIAS_VIGENTES, hoy=HOY)
    assert [(f.nombre, f.folio) for f in d.filas] == [("Pac", "F-OP-1")]


def test_endpoint_detalle(as_auditor, datos):
    resp = as_auditor.get(
        "/api/v1/dashboard/operativo/detalle",
        params={"indicador": "odas_vencidas"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["titulo"] == "ODA vencidas"
    # El endpoint usa la fecha real: las tres ODA del caso activo ya vencieron; la del cerrado no.
    assert {f["folio"] for f in body["filas"]} == {"F-OP-1"}


def test_endpoint_detalle_indicador_desconocido(as_auditor):
    resp = as_auditor.get("/api/v1/dashboard/operativo/detalle", params={"indicador": "nada"})
    assert resp.status_code == 422
