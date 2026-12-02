"""QA-010a/b/c (QA 25-11): alerta de licencia sin reintegro y medidas en la lista de reintegro."""
import datetime

from sqlalchemy import select

from app.models.alertas import AlertaNotif
from app.models.config_alerta import ConfigAlerta
from app.models.licencia import LicenciaMedica
from tests.test_reintegro_qa010 import _caso, _control, _ingreso, _paciente

HOY = datetime.date(2026, 12, 1)
TIPO = "licencia_sin_reintegro"


def _apagar_otras(db):
    for tipo in ("reca_por_solicitar", "pendiente_remitir_isl"):
        db.scalar(select(ConfigAlerta).where(ConfigAlerta.tipo == tipo)).activo = False
    db.flush()


def _licencia(db, ingreso, inicio, dias, anulada=False):
    fin = inicio + datetime.timedelta(days=dias - 1)
    db.add(LicenciaMedica(
        ingreso_id=ingreso.id, tipo_lm="6", tipo_reposo="total", cantidad_dias=dias, origen="sistema",
        fecha_inicio=inicio, fecha_termino=fin, fecha_emision=inicio, inicio_reposo=inicio,
        fin_reposo=fin, diagnostico="F43", anulada=anulada,
    ))
    db.flush()


def _alertas(db):
    return db.scalars(select(AlertaNotif).where(AlertaNotif.tipo == TIPO)).all()


def test_alerta_con_90_dias_de_licencia_y_sin_reintegro(db_session):
    from app.services.alertas import ejecutar_job_alertas

    _apagar_otras(db_session)
    largo = _ingreso(db_session, _paciente(db_session, 1))
    _licencia(db_session, largo, datetime.date(2026, 8, 1), 60)
    _licencia(db_session, largo, datetime.date(2026, 9, 30), 30)  # 90 días sin solapar
    corto = _ingreso(db_session, _paciente(db_session, 2))
    _licencia(db_session, corto, datetime.date(2026, 8, 1), 60)
    _licencia(db_session, corto, datetime.date(2026, 8, 1), 60)  # solapada: siguen siendo 60
    con_reintegro = _ingreso(db_session, _paciente(db_session, 3))
    _licencia(db_session, con_reintegro, datetime.date(2026, 6, 1), 120)
    _caso(db_session, con_reintegro, estado_reintegro="parcial")
    anuladas = _ingreso(db_session, _paciente(db_session, 4))
    _licencia(db_session, anuladas, datetime.date(2026, 6, 1), 120, anulada=True)

    ejecutar_job_alertas(db_session, actor="test", hoy=HOY)
    assert [(a.caso_tipo, a.caso_id, a.ventana_dias) for a in _alertas(db_session)] == [("ingreso", largo.id, 90)]

    # Idempotente y se resuelve al pasar a reintegro.
    ejecutar_job_alertas(db_session, actor="test", hoy=HOY)
    assert len(_alertas(db_session)) == 1
    _caso(db_session, largo, estado_reintegro="total")
    ejecutar_job_alertas(db_session, actor="test", hoy=HOY)
    assert [a.estado for a in _alertas(db_session)] == ["resuelta"]


def test_el_umbral_se_configura(db_session):
    from app.services.alertas import ejecutar_job_alertas

    _apagar_otras(db_session)
    db_session.scalar(select(ConfigAlerta).where(ConfigAlerta.tipo == TIPO)).dias = 45
    ing = _ingreso(db_session, _paciente(db_session, 5))
    _licencia(db_session, ing, datetime.date(2026, 9, 1), 50)
    ejecutar_job_alertas(db_session, actor="test", hoy=HOY)
    assert len(_alertas(db_session)) == 1


def test_lista_de_reintegro_con_verificacion_y_conocimiento_de_medidas(db_session, as_admin):
    caso = _caso(db_session, _ingreso(db_session, _paciente(db_session, 6)))
    ingreso = caso.ingreso_id
    from app.models.ingreso import Ingreso

    ing = db_session.get(Ingreso, ingreso)
    c1 = _control(db_session, ing, datetime.date(2026, 11, 5), None)
    c1.medidas_mitigacion, c1.verificacion_medidas = "Paciente no tiene conocimiento de medidas de mitigación", "No"
    c2 = _control(db_session, ing, datetime.date(2026, 11, 20), None)
    c2.medidas_mitigacion = "Paciente en conocimiento de medidas de mitigación"
    db_session.commit()

    r = as_admin.patch(f"/api/v1/reintegros/{caso.id}", json={"verificacion_medidas": True})
    assert r.status_code == 200, r.text
    assert r.json()["verificacion_medidas"] is True

    fila = next(f for f in as_admin.get("/api/v1/reintegros/panel").json()["activos"] if f["caso_id"] == caso.id)
    assert fila["verificacion_medidas"] is True
    assert fila["conocimiento_medidas"] == "Paciente en conocimiento de medidas de mitigación"
    assert fila["fecha_conocimiento_medidas"] == "2026-11-20"
    assert fila["verificacion_medidas_salutem"] == "No"
