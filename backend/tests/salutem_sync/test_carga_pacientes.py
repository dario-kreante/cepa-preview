"""Paso a producción (16-12-2026): carga inicial de pacientes desde SALUTEM, exclusión de los
pacientes de prueba (SIN IDENTIFICACION) y regla de 2 meses para los históricos."""

from datetime import date

import pytest
from sqlalchemy import select

from app.config import get_settings
from app.integrations.salutem.models import EstadoCitaSalutem, TipoFechaCita
from app.models.alertas import AlertaNotif
from app.models.audit_log import AuditLog
from app.models.paciente import Paciente
from app.models.salutem_copia import SalutemAtencion, SalutemCita, SalutemPersona
from app.models.salutem_sync import SalutemSyncEjecucion
from app.services.salutem_sync.barrido import barrer_dia
from app.services.salutem_sync.borradores import crear_borradores
from app.services.salutem_sync.carga_pacientes import (
    TIPO_PERSONAS,
    CargaAbortadaError,
    ResultadoCarga,
    copiar_personas,
    crear_pacientes,
    restar_meses,
)
from app.services.salutem_sync.filtro import es_sin_identificacion
from app.services.salutem_sync.orquestador import Opciones, correr
from tests.salutem_sync.conftest import AHORA
from tests.salutem_sync.test_borradores import _atencion, _persona

HOY = date(2026, 9, 16)  # AHORA en Santiago
SIN_ID = {"identificacion": "sin_id_900", "tipoIdentificacion": "SIN IDENTIFICACION"}
AGENDADO = int(EstadoCitaSalutem.AGENDADO)
ANULADO = int(EstadoCitaSalutem.ANULADO)


@pytest.fixture
def excluir(monkeypatch):
    monkeypatch.setattr(get_settings(), "salutem_excluir_sin_identificacion", True)


def _pacientes(db):
    return {p.salutem_persona_id: p for p in db.scalars(select(Paciente))}


def _alertas(db):
    return list(db.scalars(select(AlertaNotif)))


def _cita(db, cita_id, persona, fecha, estado=AGENDADO):
    db.add(SalutemCita(cita_id=cita_id, persona_id=persona, fecha_cita=fecha, estado_id=estado,
                       contenido={}, hash_contenido="x", visto_primera_vez=AHORA,
                       visto_ultima_vez=AHORA, cambiado_en=AHORA))
    db.flush()


# ── Reglas sueltas ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("dia, esperado", [
    (date(2026, 12, 16), date(2026, 10, 16)),
    (date(2026, 12, 31), date(2026, 10, 31)),
    (date(2026, 4, 30), date(2026, 2, 28)),
    (date(2026, 1, 15), date(2025, 11, 15)),
])
def test_restar_meses(dia, esperado):
    assert restar_meses(dia, 2) == esperado


@pytest.mark.parametrize("contenido, esperado", [
    ({"identificacion": "sin_id_1206850", "tipoIdentificacion": "SIN IDENTIFICACION"}, True),
    ({"identificacion": "SIN_ID_5", "tipoIdentificacion": None}, True),
    ({"identificacion": "", "tipoIdentificacion": "RUT"}, True),
    ({"identificacion": "12345678-5", "tipoIdentificacion": "RUT"}, False),
    ({"identificacion": "100.123.456-K", "tipoIdentificacion": "RUT PROVISORIO"}, False),
    ({"identificacion": "AB123456", "tipoIdentificacion": "PASAPORTE"}, False),
])
def test_es_sin_identificacion(contenido, esperado):
    assert es_sin_identificacion(contenido) is esperado


# ── El sync no copia lo de los pacientes de prueba ──────────────────────────

def test_con_la_exclusion_no_se_copian_citas_ni_atenciones_de_prueba(db_session, salutem, ritmo, excluir):
    salutem.agregar_persona(1, rut="12345678-5")
    salutem.agregar_persona(2, rut="sin_id_2", tipoIdentificacion="SIN IDENTIFICACION")
    salutem.agregar_cita(11, 1, HOY)
    salutem.agregar_atencion(11)
    salutem.agregar_cita(21, 2, HOY)
    salutem.agregar_atencion(21)

    barrer_dia(db_session, salutem, ritmo, HOY, TipoFechaCita.FECHA_CITA, AHORA)

    assert db_session.scalars(select(SalutemCita.cita_id)).all() == [11]
    assert db_session.scalars(select(SalutemAtencion.cita_id)).all() == [11]
    # La persona sí queda en la copia: así se sabe que es de prueba sin volver a pedirla.
    assert sorted(db_session.scalars(select(SalutemPersona.salutem_id))) == [1, 2]
    assert ("obtener_atencion", 2, 21) not in salutem.llamadas


def test_la_exclusion_borra_lo_que_ya_estaba_copiado(db_session, salutem, ritmo, monkeypatch):
    salutem.agregar_persona(2, rut="sin_id_2", tipoIdentificacion="SIN IDENTIFICACION")
    salutem.agregar_cita(21, 2, HOY)
    salutem.agregar_atencion(21)
    barrer_dia(db_session, salutem, ritmo, HOY, TipoFechaCita.FECHA_CITA, AHORA)
    assert db_session.scalars(select(SalutemCita.cita_id)).all() == [21]

    monkeypatch.setattr(get_settings(), "salutem_excluir_sin_identificacion", True)
    barrer_dia(db_session, salutem, ritmo, HOY, TipoFechaCita.FECHA_CITA, AHORA)

    assert db_session.scalars(select(SalutemCita.cita_id)).all() == []
    assert db_session.scalars(select(SalutemAtencion.cita_id)).all() == []


def test_sin_la_exclusion_todo_sigue_igual(db_session, salutem, ritmo):
    salutem.agregar_persona(2, rut="sin_id_2", tipoIdentificacion="SIN IDENTIFICACION")
    salutem.agregar_cita(21, 2, HOY)
    salutem.agregar_atencion(21)

    barrer_dia(db_session, salutem, ritmo, HOY, TipoFechaCita.FECHA_CITA, AHORA)

    assert db_session.scalars(select(SalutemAtencion.cita_id)).all() == [21]


def test_los_borradores_no_incluyen_a_los_de_prueba(db_session, excluir):
    _persona(db_session, 7100)
    _atencion(db_session, 71000, persona=7100)
    _persona(db_session, 7200, **SIN_ID)
    _atencion(db_session, 72000, persona=7200)

    r = crear_borradores(db_session, AHORA, date(2026, 9, 1))

    assert r.creados == 1
    assert list(_pacientes(db_session)) == [7100]


# ── Copia de personas por día de creación ───────────────────────────────────

def test_copia_personas_por_dia_y_reanuda(db_session, salutem, ritmo):
    salutem.agregar_persona(1, fechaCreacion="2026-09-14 10:00:00")
    salutem.agregar_persona(2, rut="11111111-1", fechaCreacion="2026-09-16 09:00:00")
    r = ResultadoCarga()

    copiar_personas(db_session, salutem, ritmo, date(2026, 9, 14), HOY, AHORA, r)

    assert r.dias_copiados == 3
    assert sorted(db_session.scalars(select(SalutemPersona.salutem_id))) == [1, 2]
    assert [c for c in salutem.llamadas if c[0] == "listar_personas"] == [
        ("listar_personas", date(2026, 9, 14)),
        ("listar_personas", date(2026, 9, 15)),
        ("listar_personas", HOY),
    ]

    # Relanzada: los días cerrados no se piden de nuevo; hoy sí (siguen creándose personas).
    salutem.llamadas.clear()
    copiar_personas(db_session, salutem, ritmo, date(2026, 9, 14), HOY, AHORA, ResultadoCarga())
    assert salutem.llamadas == [("listar_personas", HOY)]


def test_copia_aborta_tras_varios_dias_caidos(db_session, salutem, ritmo):
    salutem.dias_caidos = {date(2026, 9, d) for d in range(1, 16)}

    with pytest.raises(CargaAbortadaError):
        copiar_personas(db_session, salutem, ritmo, date(2026, 9, 1), HOY, AHORA, ResultadoCarga())


# ── Pacientes: pendientes, históricos y de prueba ───────────────────────────

def _escenario(db):
    """7001: atendida hace 1 mes · 7002: atendida hace 6 meses · 7003: cita futura, atendida hace
    1 año · 7004: creada hace 1 semana, sin citas · 7005: sin actividad · 7006: de prueba ·
    7007: solo una cita anulada reciente · 7008: ya es paciente del SIGE."""
    for sid in range(7001, 7009):
        # Pasaportes (sin RUT): cada persona es distinta.
        datos = SIN_ID if sid == 7006 else {"identificacion": f"P{sid}", "tipoIdentificacion": "PASAPORTE"}
        _persona(db, sid, **datos)
    _atencion(db, 1, persona=7001, fecha="2026-08-16")
    _atencion(db, 2, persona=7002, fecha="2026-03-10")
    _atencion(db, 3, persona=7003, fecha="2025-09-10")
    _cita(db, 4, 7003, date(2026, 10, 5))
    db.get(SalutemPersona, 7004).fecha_creacion = AHORA.replace(day=9, tzinfo=None)
    db.get(SalutemPersona, 7005).fecha_creacion = AHORA.replace(year=2024, tzinfo=None)
    _atencion(db, 6, persona=7006, fecha="2026-09-15")
    _cita(db, 7, 7007, date(2026, 9, 10), estado=ANULADO)
    db.add(Paciente(nombre="YA EXISTE", salutem_persona_id=7008, estado_registro="completo"))
    db.flush()


def test_crea_pendientes_e_historicos_segun_los_ultimos_2_meses(db_session, excluir):
    _escenario(db_session)
    r = ResultadoCarga()

    crear_pacientes(db_session, HOY, r)

    estados = {sid: p.estado_registro for sid, p in _pacientes(db_session).items()}
    assert estados == {
        7001: "pendiente_folio",
        7002: "historico",
        7003: "pendiente_folio",
        7004: "pendiente_folio",
        7005: "historico",
        7007: "historico",
        7008: "completo",
    }
    assert (r.pendientes, r.historicos, r.sin_identificacion, r.ya_en_sige) == (3, 3, 1, 1)
    # Solo los pendientes llevan alerta; todos quedan auditados.
    pendientes = {p.id for p in _pacientes(db_session).values() if p.estado_registro == "pendiente_folio"}
    assert {a.caso_id for a in _alertas(db_session)} == pendientes
    creados = db_session.scalars(select(AuditLog).where(AuditLog.action == "CREATE", AuditLog.entity == "paciente"))
    assert len(list(creados)) == 6


def test_es_idempotente(db_session, excluir):
    _escenario(db_session)
    crear_pacientes(db_session, HOY, ResultadoCarga())
    r = ResultadoCarga()

    crear_pacientes(db_session, HOY, r)

    assert (r.pendientes, r.historicos) == (0, 0)
    assert len(_pacientes(db_session)) == 7


def test_simular_no_crea_nada(db_session, excluir):
    _escenario(db_session)
    r = ResultadoCarga(simulada=True)

    crear_pacientes(db_session, HOY, r, simular=True)

    assert (r.pendientes, r.historicos, r.sin_identificacion) == (3, 3, 1)
    assert list(_pacientes(db_session)) == [7008]
    assert _alertas(db_session) == []


def test_sin_la_exclusion_el_de_prueba_tambien_entra(db_session):
    _escenario(db_session)
    r = ResultadoCarga()

    crear_pacientes(db_session, HOY, r)

    assert _pacientes(db_session)[7006].estado_registro == "pendiente_folio"
    assert r.sin_identificacion == 0


# ── Un histórico que vuelve pasa a pendiente de folio ───────────────────────

def test_historico_con_atencion_nueva_vuelve_a_pendiente(db_session):
    _persona(db_session, 7002)
    _atencion(db_session, 2, persona=7002, fecha="2026-03-10")
    crear_pacientes(db_session, HOY, ResultadoCarga())
    [p] = _pacientes(db_session).values()
    assert p.estado_registro == "historico"

    corte = HOY  # SALUTEM_BORRADORES_DESDE = día de la carga
    assert crear_borradores(db_session, AHORA, corte).reactivados == 0
    _atencion(db_session, 9, persona=7002, fecha="2026-09-16")
    r = crear_borradores(db_session, AHORA, corte)

    assert (r.creados, r.reactivados) == (0, 1)
    assert p.estado_registro == "pendiente_folio"
    [a] = _alertas(db_session)
    assert (a.caso_id, a.tipo) == (p.id, "paciente_pendiente_folio")
    ultima = db_session.scalars(select(AuditLog).order_by(AuditLog.id.desc())).first()
    assert (ultima.action, ultima.valor_anterior, ultima.valor_nuevo) == ("UPDATE", "historico", "pendiente_folio")


def test_historico_con_cita_agendada_vuelve_a_pendiente(db_session):
    _persona(db_session, 7002)
    crear_pacientes(db_session, HOY, ResultadoCarga())
    _cita(db_session, 9, 7002, date(2026, 9, 30))

    assert crear_borradores(db_session, AHORA, HOY).reactivados == 1


# ── Modo `pacientes` del sync ───────────────────────────────────────────────

def test_modo_pacientes_de_punta_a_punta(db_session, salutem, ritmo, excluir):
    salutem.agregar_persona(1, fechaCreacion="2026-09-15 10:00:00")
    salutem.agregar_persona(2, rut="sin_id_2", tipoIdentificacion="SIN IDENTIFICACION",
                            fechaCreacion="2026-09-15 11:00:00")
    salutem.agregar_persona(3, rut="11111111-1", fechaCreacion="2026-09-14 11:00:00")

    codigo = correr("pacientes", db_session, salutem, ritmo, ahora=lambda: AHORA, habilitado=True,
                    dueno="test", opciones=Opciones(desde=date(2026, 9, 14)))

    assert codigo == 0
    assert {sid: p.estado_registro for sid, p in _pacientes(db_session).items()} == {
        1: "pendiente_folio", 3: "pendiente_folio"}
    [e] = db_session.scalars(select(SalutemSyncEjecucion).where(SalutemSyncEjecucion.modo == "pacientes"))
    assert e.estado == "ok"


def test_modo_pacientes_sin_desde_falla(db_session, salutem, ritmo):
    codigo = correr("pacientes", db_session, salutem, ritmo, ahora=lambda: AHORA, habilitado=True,
                    dueno="test", opciones=Opciones())
    assert codigo == 1


def test_modo_pacientes_simulado(db_session, salutem, ritmo):
    salutem.agregar_persona(1, fechaCreacion="2026-09-15 10:00:00")

    correr("pacientes", db_session, salutem, ritmo, ahora=lambda: AHORA, habilitado=True,
           dueno="test", opciones=Opciones(desde=date(2026, 9, 15), simular=True))

    assert _pacientes(db_session) == {}
    assert db_session.get(SalutemPersona, 1) is not None
    from app.models.salutem_sync import SalutemSyncDia
    assert db_session.get(SalutemSyncDia, (date(2026, 9, 15), TIPO_PERSONAS)) is not None
