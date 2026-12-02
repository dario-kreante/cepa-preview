"""Q-020 / Q-021 (QA 25-11): corregir o anular indicaciones y seguimientos de tratamiento."""
from tests.test_farmacos_023_api import _setup_registro

BASE = "/api/v1/registro-farmacologico"


def _indicacion(client, ingreso_id, medicamento="Sertralina"):
    r = client.post(f"{BASE}/{ingreso_id}/esquema", json={
        "medicamento": medicamento, "dosis": "50 mg", "frecuencia": "c/24h",
    })
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_editar_y_anular_indicacion(as_admin):
    ingreso_id = _setup_registro(as_admin, rut="13.131.313-6")
    a = _indicacion(as_admin, ingreso_id)
    b = _indicacion(as_admin, ingreso_id, "Quetiapina")

    r = as_admin.patch(f"{BASE}/{ingreso_id}/esquema/{a}", json={"dosis": "100 mg"})
    assert r.status_code == 200, r.text
    assert r.json()["dosis"] == "100 mg" and r.json()["medicamento"] == "Sertralina"

    r = as_admin.post(f"{BASE}/{ingreso_id}/esquema/{b}/anular")
    assert r.status_code == 200 and r.json()["anulada"] is True and r.json()["vigente"] is False

    lista = as_admin.get(f"{BASE}/{ingreso_id}/esquema").json()
    assert [(i["id"], i["anulada"]) for i in lista] == [(a, False), (b, True)]  # anuladas al final
    assert as_admin.patch(f"{BASE}/{ingreso_id}/esquema/{b}", json={"dosis": "1"}).status_code == 409


def test_editar_y_anular_seguimiento(as_admin):
    ingreso_id = _setup_registro(as_admin, rut="14.141.414-3")
    crear = lambda obs: as_admin.post(f"{BASE}/{ingreso_id}/seguimiento", json={  # noqa: E731
        "disminucion_farmacos": False, "cambio_esquema": False, "observaciones": obs,
    }).json()["id"]
    a, b = crear("Estable"), crear("Por error")

    r = as_admin.patch(f"{BASE}/{ingreso_id}/seguimiento/{a}", json={
        "disminucion_farmacos": True, "plan_disminucion": "Bajar a la mitad en 2 semanas",
    })
    assert r.status_code == 200, r.text
    assert r.json()["disminucion_farmacos"] is True
    # Mismas reglas que al crear: disminución sin plan no.
    r = as_admin.patch(f"{BASE}/{ingreso_id}/seguimiento/{a}", json={"plan_disminucion": ""})
    assert r.status_code == 422

    r = as_admin.post(f"{BASE}/{ingreso_id}/seguimiento/{b}/anular")
    assert r.status_code == 200 and r.json()["anulado"] is True
    lista = {s["id"]: s for s in as_admin.get(f"{BASE}/{ingreso_id}/seguimiento").json()}
    assert lista[a]["plan_disminucion"] == "Bajar a la mitad en 2 semanas"
    assert lista[b]["anulado"] is True


def test_no_se_edita_un_registro_de_otro_ingreso(as_admin):
    uno = _setup_registro(as_admin, rut="15.151.515-0")
    otro = _setup_registro(as_admin, rut="16.161.616-8")
    ind = _indicacion(as_admin, uno)
    assert as_admin.patch(f"{BASE}/{otro}/esquema/{ind}", json={"dosis": "1"}).status_code == 404
    assert as_admin.post(f"{BASE}/{otro}/esquema/{ind}/anular").status_code == 404
