"""QA 09-12: un caso EPT se cierra desde la ficha; cerrado no genera alertas de plazo."""

from tests.test_ept_alertas_al_guardar import (
    HOY,
    _alertas,
    _crear_caso,
    _plazo_id,
    _plazos_hoy,
)

from app.services.alertas import ejecutar_job_alertas


def test_cerrar_caso_resuelve_sus_alertas(as_admin, ingreso_fixture, db_session):
    caso_id = _crear_caso(as_admin, ingreso_fixture.id)
    _plazos_hoy(as_admin, caso_id)
    as_admin.post(
        f"/api/v1/casos-ept/{caso_id}/proceso",
        json={"caso_ept_id": caso_id, "plazo_insumos_empresa": HOY.isoformat()},
    )

    r = as_admin.patch(f"/api/v1/casos-ept/{caso_id}", json={"estado": "cerrado"})

    assert r.status_code == 200, r.text
    assert r.json()["estado"] == "cerrado"
    plazos = _alertas(db_session, caso_tipo="ept", caso_id=_plazo_id(db_session, caso_id))
    insumos = _alertas(db_session, caso_tipo="caso_ept", caso_id=caso_id)
    assert plazos and insumos
    assert {a.estado for a in plazos + insumos} == {"resuelta"}


def test_caso_cerrado_no_vuelve_a_generar_alertas(as_admin, ingreso_fixture, db_session):
    caso_id = _crear_caso(as_admin, ingreso_fixture.id)
    _plazos_hoy(as_admin, caso_id)
    as_admin.patch(f"/api/v1/casos-ept/{caso_id}", json={"estado": "cerrado"})

    ejecutar_job_alertas(db_session, actor="t", hoy=HOY)

    alertas = _alertas(db_session, caso_tipo="ept", caso_id=_plazo_id(db_session, caso_id))
    assert {a.estado for a in alertas} == {"resuelta"}


def test_reabrir_caso_vuelve_a_generar_alertas(as_admin, ingreso_fixture, db_session):
    caso_id = _crear_caso(as_admin, ingreso_fixture.id)
    _plazos_hoy(as_admin, caso_id)
    as_admin.patch(f"/api/v1/casos-ept/{caso_id}", json={"estado": "cerrado"})

    r = as_admin.patch(f"/api/v1/casos-ept/{caso_id}", json={"estado": "abierto"})

    assert r.status_code == 200, r.text
    alertas = _alertas(db_session, caso_tipo="ept", caso_id=_plazo_id(db_session, caso_id))
    assert "pendiente" in {a.estado for a in alertas}


def test_caso_cerrado_sale_del_listado_de_activos(as_admin, ingreso_fixture):
    caso_id = _crear_caso(as_admin, ingreso_fixture.id)
    as_admin.patch(f"/api/v1/casos-ept/{caso_id}", json={"estado": "cerrado"})

    r = as_admin.get("/api/v1/casos-ept", params={"estado": "abierto"})

    assert r.status_code == 200, r.text
    assert caso_id not in [c["id"] for c in r.json()]
