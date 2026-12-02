"""QA 25-11 · Seguimiento EPT: QA-014, Q-023c a Q-023g."""
from datetime import date

from app.domain.enums_ept import region_con_portal
from app.models.ingreso import Ingreso
from app.models.paciente import Paciente
from tests.test_ept_caso_api import _payload

BASE = "/api/v1/casos-ept"


def _otro_ingreso(db, rut, nombre, folio):
    p = Paciente(rut=rut, nombre=nombre, region="Biobío")
    db.add(p)
    db.flush()
    ing = Ingreso(
        paciente_id=p.id, folio=folio, folio_manual=True, fecha_ingreso=date(2026, 10, 1),
        tipo_derivacion="DIEP", tipo_ingreso="convenio", diagnostico="x", estado="activo",
    )
    db.add(ing)
    db.flush()
    return ing


def test_region_con_portal():
    assert region_con_portal("Biobío") and region_con_portal("La Araucanía")
    assert region_con_portal("Región del Biobio") and region_con_portal("ARAUCANIA")
    assert not region_con_portal("Maule") and not region_con_portal(None)


def test_guarda_los_campos_de_seguimiento_y_las_fechas(as_admin, ingreso_fixture):
    r = as_admin.post(BASE, json=_payload(
        ingreso_fixture.id, folio_ept="EPT-123", observaciones="Agentes hostiles: jefatura",
        fechas_entrevista=["2026-11-12", "2026-11-05", "2026-11-12"],
    ))
    assert r.status_code == 201, r.text
    caso = r.json()
    assert caso["folio_ept"] == "EPT-123"
    assert caso["observaciones"] == "Agentes hostiles: jefatura"
    assert caso["fechas_entrevista"] == ["2026-11-05", "2026-11-12"]  # sin repetir, ordenadas

    r = as_admin.patch(f"{BASE}/{caso['id']}", json={
        "informe_realizado": True, "obstaculizaciones": "Empresa no entrega insumos",
        "fechas_entrevista": ["2026-11-05", "2026-11-19", "2026-12-01"],
    })
    assert r.status_code == 200, r.text
    caso = as_admin.get(f"{BASE}/{caso['id']}").json()
    assert caso["informe_realizado"] is True
    assert caso["obstaculizaciones"] == "Empresa no entrega insumos"
    assert caso["fechas_entrevista"] == ["2026-11-05", "2026-11-19", "2026-12-01"]


def test_portal_peritaje_solo_en_biobio_y_araucania(as_admin, db_session, ingreso_fixture):
    # Maule: «No aplica» aunque se envíe Sí.
    maule = as_admin.post(BASE, json=_payload(ingreso_fixture.id, portal_peritaje=True)).json()
    assert maule["portal_peritaje"] is None and maule["portal_peritaje_habilitado"] is False

    ing = _otro_ingreso(db_session, "111111111", "Ana Bio", "F-BIO-1")
    bio = as_admin.post(BASE, json=_payload(
        ing.id, rut_trabajador="11.111.111-1", region_trabajador="Biobío", portal_peritaje=True,
    )).json()
    assert bio["portal_peritaje"] is True and bio["portal_peritaje_habilitado"] is True


def test_aplica_portal_no_quita_el_plazo_y_la_alerta_del_portal(as_admin, db_session, ingreso_fixture):
    caso = as_admin.post(BASE, json=_payload(ingreso_fixture.id)).json()
    assert caso["aplica_portal_efectivo"] is True  # sin marcar = Sí (comportamiento previo)
    r = as_admin.post(f"{BASE}/{caso['id']}/plazos", json={"caso_ept_id": caso["id"]})
    assert r.status_code == 201, r.text
    assert r.json()["plazo_portal_isl"] is not None

    as_admin.patch(f"{BASE}/{caso['id']}", json={"aplica_portal": False})
    plazos = as_admin.get(f"{BASE}/{caso['id']}/plazos").json()
    assert plazos["plazo_portal_isl"] is None
    assert plazos["plazo_informe_ept"] is not None

    # Volver a Sí recalcula el plazo automático.
    as_admin.patch(f"{BASE}/{caso['id']}", json={"aplica_portal": True})
    assert as_admin.get(f"{BASE}/{caso['id']}/plazos").json()["plazo_portal_isl"] is not None


def test_sin_portal_no_genera_alerta_de_portal(as_admin, db_session, ingreso_fixture):
    from app.models.alertas import AlertaNotif

    caso = as_admin.post(BASE, json=_payload(
        ingreso_fixture.id, fecha_ingreso_ept=date.today().isoformat(), aplica_portal=False,
    )).json()
    hoy = date.today().isoformat()
    as_admin.post(f"{BASE}/{caso['id']}/plazos", json={
        "caso_ept_id": caso["id"], "plazo_informe_ept": hoy, "plazo_portal_isl": hoy,
    })
    tipos = {a.tipo for a in db_session.query(AlertaNotif).all()}
    assert "plazo_isl" not in tipos


def test_lista_los_casos_activos_sin_buscar_paciente(as_admin, db_session, ingreso_fixture):
    abierto = as_admin.post(BASE, json=_payload(ingreso_fixture.id)).json()
    ing = _otro_ingreso(db_session, "111111111", "Ana Bio", "F-BIO-1")
    as_admin.post(BASE, json=_payload(
        ing.id, rut_trabajador="11.111.111-1", corresponde_ept=False,
    ))
    r = as_admin.get(BASE, params={"estado": "abierto"})
    assert r.status_code == 200, r.text
    assert [(c["id"], c["folio"]) for c in r.json()] == [(abierto["id"], "F-2026-TEST")]


def test_entrevistas_del_mes_por_epetista(as_admin, db_session, ingreso_fixture):
    as_admin.post(BASE, json=_payload(
        ingreso_fixture.id, eista="Ana González",
        fechas_entrevista=["2026-11-05", "2026-11-20", "2026-12-02"],
    ))
    ing = _otro_ingreso(db_session, "111111111", "Ana Bio", "F-BIO-1")
    as_admin.post(BASE, json=_payload(
        ing.id, rut_trabajador="11.111.111-1", eista="Luis Pérez", fechas_entrevista=["2026-11-30"],
    ))
    ing3 = _otro_ingreso(db_session, "222222222", "Sin entrevistas", "F-SIN-1")
    as_admin.post(BASE, json=_payload(ing3.id, rut_trabajador="22.222.222-2"))

    r = as_admin.get(f"{BASE}/entrevistas-mes", params={"mes": "2026-11"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert sorted((c["folio"], c["entrevistas_mes"]) for c in body["casos"]) == [
        ("F-2026-TEST", 2), ("F-BIO-1", 1),
    ]
    assert body["por_epetista"] == [
        {"eista": "Ana González", "casos": 1, "entrevistas": 2},
        {"eista": "Luis Pérez", "casos": 1, "entrevistas": 1},
    ]
    assert as_admin.get(f"{BASE}/entrevistas-mes", params={"mes": "2026-13"}).status_code == 422


def test_fechas_de_entrevista_fijan_el_numero_del_proceso(as_admin, ingreso_fixture):
    caso = as_admin.post(BASE, json=_payload(
        ingreso_fixture.id, fechas_entrevista=["2026-11-05", "2026-11-06"],
    )).json()
    r = as_admin.post(f"{BASE}/{caso['id']}/proceso", json={"caso_ept_id": caso["id"], "num_entrevistas": 0})
    assert r.status_code == 201, r.text
    assert r.json()["num_entrevistas"] == 2
    as_admin.patch(f"{BASE}/{caso['id']}", json={"fechas_entrevista": ["2026-11-05"]})
    assert as_admin.get(f"{BASE}/{caso['id']}/proceso").json()["num_entrevistas"] == 1


def test_guardar_sin_cambiar_fechas_no_borra_el_numero_de_entrevistas(as_admin, ingreso_fixture):
    """Caso antiguo: N° de entrevistas escrito a mano, sin fechas. Un PATCH con [] no lo pisa."""
    caso = as_admin.post(BASE, json=_payload(ingreso_fixture.id)).json()
    as_admin.post(f"{BASE}/{caso['id']}/proceso", json={"caso_ept_id": caso["id"], "num_entrevistas": 3})
    r = as_admin.patch(f"{BASE}/{caso['id']}", json={"fechas_entrevista": [], "informe_realizado": True})
    assert r.status_code == 200, r.text
    assert as_admin.get(f"{BASE}/{caso['id']}/proceso").json()["num_entrevistas"] == 3


def test_patch_sin_tocar_el_portal_no_crea_plazo_de_portal(as_admin, db_session, ingreso_fixture):
    from app.models.ept import PlazoEpt

    caso = as_admin.post(BASE, json=_payload(ingreso_fixture.id)).json()
    db_session.add(PlazoEpt(caso_ept_id=caso["id"], plazo_informe_ept=date(2026, 1, 25)))
    db_session.commit()
    as_admin.patch(f"{BASE}/{caso['id']}", json={"observaciones": "x"})
    assert as_admin.get(f"{BASE}/{caso['id']}/plazos").json()["plazo_portal_isl"] is None


def test_se_puede_volver_a_sin_registrar(as_admin, ingreso_fixture):
    caso = as_admin.post(BASE, json=_payload(ingreso_fixture.id, folio_ept="EPT-1")).json()
    as_admin.patch(f"{BASE}/{caso['id']}", json={"informe_realizado": True})
    r = as_admin.patch(f"{BASE}/{caso['id']}", json={"informe_realizado": None, "folio_ept": None})
    assert (r.json()["informe_realizado"], r.json()["folio_ept"]) == (None, None)
