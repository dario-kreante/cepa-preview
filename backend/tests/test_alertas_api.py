"""Tests de integración de los endpoints de alertas (CEPA-100, CEPA-101).

Desviación 1: el helper _alerta_en_bd usa AlertaNotif (tabla alerta_notif).
Desviación 3: el usuario_id del fixture as_admin no es fijo — se obtiene
via /whoami-test para asegurar que las alertas se asignen al usuario correcto.
"""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.alertas import AlertaNotif


def _get_user_id(client: TestClient) -> int:
    """Obtiene el id real del usuario autenticado via /whoami-test."""
    return client.get("/whoami-test").json()["id"]


def _alerta_en_bd(
    db: Session,
    *,
    usuario_id: int | None,
    tipo: str = "oda_por_vencer",
) -> AlertaNotif:
    """Helper: inserta una alerta directamente para setup de tests."""
    alerta = AlertaNotif(
        tipo=tipo,
        estado="pendiente",
        caso_id=999,
        caso_tipo="oda",
        usuario_id=usuario_id,
        plazo_objetivo=datetime.now(timezone.utc) + timedelta(days=3),
        ventana_dias=7,
        email_enviado=False,
    )
    db.add(alerta)
    db.commit()
    db.refresh(alerta)
    return alerta


# ---------------------------------------------------------------------------
# Endpoint: POST /api/v1/alertas/ejecutar-job
# ---------------------------------------------------------------------------


def test_job_requiere_autenticacion(client: TestClient):
    resp = client.post("/api/v1/alertas/ejecutar-job")
    assert resp.status_code == 401


def test_job_ejecutable_por_admin(as_admin: TestClient):
    resp = as_admin.post("/api/v1/alertas/ejecutar-job")
    # El job puede no generar alertas si no hay hitos en la BD de test,
    # pero debe responder 200 con un resumen.
    assert resp.status_code == 200
    cuerpo = resp.json()
    assert "alertas_generadas" in cuerpo
    assert isinstance(cuerpo["alertas_generadas"], int)


def test_job_accesible_por_auditor(as_auditor: TestClient):
    # CA-012 (QA 25-11): perfiles acumulativos; antes este rol recibía 403.
    resp = as_auditor.post("/api/v1/alertas/ejecutar-job")
    assert resp.status_code in (200, 201, 204), resp.text


# ---------------------------------------------------------------------------
# Endpoint: GET /api/v1/alertas
# ---------------------------------------------------------------------------


def test_listar_alertas_requiere_autenticacion(client: TestClient):
    resp = client.get("/api/v1/alertas")
    assert resp.status_code == 401


def test_admin_ve_sus_alertas(as_admin: TestClient, db_session: Session):
    uid = _get_user_id(as_admin)
    _alerta_en_bd(db_session, usuario_id=uid, tipo="oda_por_vencer")
    resp = as_admin.get("/api/v1/alertas")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert any(a["tipo"] == "oda_por_vencer" for a in data)


def test_auditor_puede_leer_alertas(as_auditor: TestClient, db_session: Session):
    # TC-101-04: auditor tiene lectura (ve todas las alertas)
    _alerta_en_bd(db_session, usuario_id=1, tipo="receta_por_renovar")
    resp = as_auditor.get("/api/v1/alertas")
    assert resp.status_code == 200


def test_panel_sin_alertas_devuelve_lista_vacia(as_admin: TestClient, db_session: Session):
    # TC-101-05: usuario sin alertas → lista vacía, sin error
    resp = as_admin.get("/api/v1/alertas")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


# ---------------------------------------------------------------------------
# Endpoint: PATCH /api/v1/alertas/{id}
# ---------------------------------------------------------------------------


def test_marcar_alerta_resuelta(as_admin: TestClient, db_session: Session):
    # TC-101-02, CA-4: cambiar estado a resuelta
    uid = _get_user_id(as_admin)
    alerta = _alerta_en_bd(db_session, usuario_id=uid, tipo="control_medico")
    resp = as_admin.patch(f"/api/v1/alertas/{alerta.id}", json={"estado": "resuelta"})
    assert resp.status_code == 200
    assert resp.json()["estado"] == "resuelta"
    assert resp.json()["resuelta_en"] is not None


def test_marcar_alerta_leida(as_admin: TestClient, db_session: Session):
    uid = _get_user_id(as_admin)
    alerta = _alerta_en_bd(db_session, usuario_id=uid, tipo="vencimiento_licencia")
    resp = as_admin.patch(f"/api/v1/alertas/{alerta.id}", json={"estado": "leida"})
    assert resp.status_code == 200
    assert resp.json()["estado"] == "leida"


def test_auditor_puede_cambiar_estado(as_auditor: TestClient, db_session: Session):
    # CA-012 (QA 25-11): perfiles acumulativos; antes este rol recibía 403.
    # TC-101-04: auditor no puede editar
    alerta = _alerta_en_bd(db_session, usuario_id=1)
    resp = as_auditor.patch(f"/api/v1/alertas/{alerta.id}", json={"estado": "resuelta"})
    assert resp.status_code in (200, 201, 204), resp.text


def test_cambiar_estado_alerta_inexistente(as_admin: TestClient):
    resp = as_admin.patch("/api/v1/alertas/99999", json={"estado": "resuelta"})
    assert resp.status_code == 404


def test_segregacion_admin_no_ve_alertas_de_otro_usuario(
    as_admin: TestClient, db_session: Session
):
    # TC-101-03: admin A no ve alertas de usuario_id=9999
    _alerta_en_bd(db_session, usuario_id=9999, tipo="oda_por_vencer")
    resp = as_admin.get("/api/v1/alertas")
    assert resp.status_code == 200
    ids_usuario = {a["usuario_id"] for a in resp.json()}
    assert 9999 not in ids_usuario


def test_admin_ve_tambien_las_alertas_sin_asignar(as_admin: TestClient, db_session: Session):
    """Una alerta de un ingreso sin profesional asignado la ven todas las Administrativas."""
    sin_asignar = _alerta_en_bd(db_session, usuario_id=None, tipo="licencia_en_control")
    _alerta_en_bd(db_session, usuario_id=9999, tipo="oda_por_vencer")
    resp = as_admin.get("/api/v1/alertas")
    assert resp.status_code == 200
    ids = {a["id"] for a in resp.json()}
    assert sin_asignar.id in ids
    assert 9999 not in {a["usuario_id"] for a in resp.json()}


def test_admin_puede_resolver_una_alerta_sin_asignar(as_admin: TestClient, db_session: Session):
    alerta = _alerta_en_bd(db_session, usuario_id=None, tipo="receta_en_control")
    resp = as_admin.patch(f"/api/v1/alertas/{alerta.id}", json={"estado": "resuelta"})
    assert resp.status_code == 200
    assert resp.json()["estado"] == "resuelta"


def test_admin_no_puede_cambiar_la_alerta_de_otro_usuario(as_admin: TestClient, db_session: Session):
    alerta = _alerta_en_bd(db_session, usuario_id=9999, tipo="oda_por_vencer")
    resp = as_admin.patch(f"/api/v1/alertas/{alerta.id}", json={"estado": "resuelta"})
    assert resp.status_code == 404
    db_session.refresh(alerta)
    assert alerta.estado == "pendiente"


def test_coordinacion_puede_cambiar_cualquier_alerta(as_coordinacion: TestClient, db_session: Session):
    alerta = _alerta_en_bd(db_session, usuario_id=9999, tipo="oda_por_vencer")
    resp = as_coordinacion.patch(f"/api/v1/alertas/{alerta.id}", json={"estado": "leida"})
    assert resp.status_code == 200


# Al hacer clic en "ODA por vencer" el panel abre la ficha: el listado trae el paciente del caso.
def test_listado_trae_paciente_de_la_oda(as_admin: TestClient, db_session: Session):
    from datetime import date

    from app.models.oda import Oda

    ingreso = as_admin.post(
        "/api/v1/ingresos",
        json={
            "rut": "11.111.111-1", "nombre": "Ana González", "sexo": "F", "edad": 33,
            "region": "Maule", "diagnostico": "x", "tipo_derivacion": "DIAT",
            "tipo_ingreso": "convenio", "modelo_tratamiento": "ambulatorio",
            "fecha_ingreso": "2026-06-10",
        },
    ).json()
    oda = Oda(ingreso_id=ingreso["id"], identificador="ODA-1", fecha_vencimiento=date(2026, 10, 20))
    db_session.add(oda)
    db_session.flush()
    alerta = _alerta_en_bd(db_session, usuario_id=None)
    alerta.caso_id = oda.id
    sin_caso = _alerta_en_bd(db_session, usuario_id=None, tipo="plazo_ept")
    sin_caso.caso_tipo = "ept"
    db_session.commit()

    data = {a["id"]: a for a in as_admin.get("/api/v1/alertas").json()}
    assert data[alerta.id]["paciente_id"] == ingreso["paciente_id"]
    assert data[sin_caso.id]["paciente_id"] is None


# La alerta de inasistencia cuelga de la cita de SALUTEM: el listado trae el paciente de esa cita.
def test_listado_trae_paciente_de_la_cita_salutem(as_admin: TestClient, db_session: Session):
    from datetime import date

    from app.models.cita import Cita

    ingreso = as_admin.post(
        "/api/v1/ingresos",
        json={
            "rut": "11.111.111-1", "nombre": "Ana González", "sexo": "F", "edad": 33,
            "region": "Maule", "diagnostico": "x", "tipo_derivacion": "DIAT",
            "tipo_ingreso": "convenio", "modelo_tratamiento": "ambulatorio",
            "fecha_ingreso": "2026-06-10",
        },
    ).json()
    db_session.add(
        Cita(ingreso_id=ingreso["id"], estado="inasistencia", fecha=date(2026, 10, 14),
             origen="SALUTEM", salutem_cita_id=777001)
    )
    con_cita = _alerta_en_bd(db_session, usuario_id=None, tipo="inasistencia")
    con_cita.caso_tipo, con_cita.caso_id = "salutem_cita", 777001
    huerfana = _alerta_en_bd(db_session, usuario_id=None, tipo="inasistencia")
    huerfana.caso_tipo, huerfana.caso_id = "salutem_cita", 777002
    db_session.commit()

    data = {a["id"]: a for a in as_admin.get("/api/v1/alertas").json()}
    assert data[con_cita.id]["paciente_id"] == ingreso["paciente_id"]
    assert data[huerfana.id]["paciente_id"] is None


# QA-001: el listado trae el paciente y el caso EPT reales de las alertas que genera el job.
def _ingreso_api(client: TestClient, rut: str, nombre: str) -> dict:
    return client.post(
        "/api/v1/ingresos",
        json={
            "rut": rut, "nombre": nombre, "sexo": "F", "edad": 33,
            "region": "Maule", "diagnostico": "x", "tipo_derivacion": "DIAT",
            "tipo_ingreso": "convenio", "modelo_tratamiento": "ambulatorio",
            "fecha_ingreso": "2026-06-10",
        },
    ).json()


def _caso_ept(db: Session, ingreso_id: int):
    from datetime import date

    from app.models.ept import CasoEpt

    caso = CasoEpt(
        ingreso_id=ingreso_id, mes="Junio 2026", fecha_ingreso_ept=date(2026, 6, 20),
        nombre_trabajador="Trabajador", rut_trabajador="12.345.678-5", region_trabajador="Maule",
        eista="E", factor_riesgo="carga_fisica", corresponde_ept=True, estado="abierto",
    )
    db.add(caso)
    db.flush()
    return caso


def test_alerta_de_plazo_ept_trae_el_paciente_y_el_caso_no_el_id_del_plazo(
    as_admin: TestClient, db_session: Session
):
    from datetime import date, timedelta

    from app.models.ept import PlazoEpt
    from app.services.alertas import ejecutar_job_alertas

    ana = _ingreso_api(as_admin, "11.111.111-1", "Ana SinPlazos")
    bea = _ingreso_api(as_admin, "22.222.222-2", "Bea ConPlazo")
    caso_ana = _caso_ept(db_session, ana["id"])
    caso_bea = _caso_ept(db_session, bea["id"])
    # id del plazo distinto al del caso (y igual al caso de Ana, que no tiene plazos): el error
    # de resolver caso_id como CasoEpt.id le asignaría la alerta a Ana.
    db_session.add(PlazoEpt(id=caso_ana.id, caso_ept_id=caso_bea.id,
                            plazo_informe_ept=date.today() + timedelta(days=2)))
    db_session.commit()
    assert caso_ana.id != caso_bea.id

    ejecutar_job_alertas(db_session, actor="test")

    alertas = [a for a in as_admin.get("/api/v1/alertas").json() if a["caso_tipo"] == "ept"]
    assert alertas
    for a in alertas:
        assert a["caso_id"] == caso_ana.id  # es el id del plazo
        assert a["caso_ept_id"] == caso_bea.id
        assert a["paciente_id"] == bea["paciente_id"]
        assert a["paciente_nombre"] == "Bea ConPlazo"


def test_alerta_de_insumos_ept_trae_el_paciente_y_el_caso(as_admin: TestClient, db_session: Session):
    from datetime import date

    from app.models.ept import ProcesoEpt
    from app.services.alertas import ejecutar_job_alertas

    ana = _ingreso_api(as_admin, "11.111.111-1", "Ana Insumos")
    caso = _caso_ept(db_session, ana["id"])
    hoy = date(2026, 10, 20)
    db_session.add(ProcesoEpt(caso_ept_id=caso.id, plazo_insumos_empresa=hoy))
    db_session.commit()

    ejecutar_job_alertas(db_session, actor="test", hoy=hoy)

    alertas = [a for a in as_admin.get("/api/v1/alertas").json() if a["caso_tipo"] == "caso_ept"]
    assert len(alertas) == 1
    assert alertas[0]["caso_ept_id"] == caso.id
    assert alertas[0]["paciente_nombre"] == "Ana Insumos"


def test_listado_trae_paciente_de_la_licencia(as_admin: TestClient, db_session: Session):
    from datetime import date

    from app.models.licencia import LicenciaMedica

    ana = _ingreso_api(as_admin, "11.111.111-1", "Ana González")
    licencia = LicenciaMedica(
        ingreso_id=ana["id"], tipo_lm="1", tipo_reposo="total",
        fecha_inicio=date(2026, 6, 10), fecha_termino=date(2026, 6, 19),
        fecha_emision=date(2026, 6, 10), inicio_reposo=date(2026, 6, 10),
        fin_reposo=date(2026, 6, 19), cantidad_dias=10, diagnostico="x",
    )
    db_session.add(licencia)
    db_session.flush()
    a = _alerta_en_bd(db_session, usuario_id=None, tipo="vencimiento_licencia")
    a.caso_tipo, a.caso_id = "licencia", licencia.id
    db_session.commit()

    data = {x["id"]: x for x in as_admin.get("/api/v1/alertas").json()}
    assert data[a.id]["paciente_nombre"] == "Ana González"
