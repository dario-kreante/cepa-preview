"""Tests de CEPA-021: historial clínico farmacológico y esquema."""

import pytest


def _setup(client) -> tuple[int, int]:
    """Crea un ingreso y un registro farmacológico; devuelve (ingreso_id, registro_id)."""
    ingreso_r = client.post(
        "/api/v1/ingresos",
        json={
            "rut": "11.111.111-1",
            "nombre": "Paciente CEPA-021",
            "sexo": "F",
            "edad": 40,
            "region": "Maule",
            "diagnostico": "F32",
            "tipo_derivacion": "DIAT",
            "tipo_ingreso": "convenio",
            "modelo_tratamiento": "ambulatorio",
            "fecha_ingreso": "2026-06-10",
        },
    )
    assert ingreso_r.status_code == 201, ingreso_r.text
    ingreso_id = ingreso_r.json()["id"]

    reg_r = client.post(
        "/api/v1/registro-farmacologico",
        json={
            "ingreso_id": ingreso_id,
            "medico_tratante": "Dr. Pérez",
            "estado_farmacologico": "activo",
            "antecedentes_previos": "Depresión 2018",
            "tratamiento_previo": "Fluoxetina 20 mg (2018-2020)",
        },
    )
    assert reg_r.status_code == 201, reg_r.text
    return ingreso_id, reg_r.json()["id"]


# TC-021-01: CA-1 — antecedentes y tratamiento previo se guardan
def test_antecedentes_guardados_vinculados_al_folio(as_admin):
    ingreso_id, _ = _setup(as_admin)
    r = as_admin.get(f"/api/v1/registro-farmacologico/{ingreso_id}")
    assert r.status_code == 200
    body = r.json()
    assert "Depresión 2018" in body["antecedentes_previos"]
    assert "Fluoxetina" in body["tratamiento_previo"]


# TC-021-01: CA-2 — indicación actual con medicamento/dosis/frecuencia
def test_agregar_indicacion_actual(as_admin):
    ingreso_id, _ = _setup(as_admin)
    r = as_admin.post(
        f"/api/v1/registro-farmacologico/{ingreso_id}/esquema",
        json={"medicamento": "Sertralina", "dosis": "50 mg", "frecuencia": "c/24h"},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["medicamento"] == "Sertralina"
    assert body["dosis"] == "50 mg"
    assert body["frecuencia"] == "c/24h"
    assert body["extra_sistema"] is False
    assert body["vigente"] is True


# TC-021-02: sin dosis ni frecuencia → 422
def test_indicacion_sin_dosis_rechazada(as_admin):
    ingreso_id, _ = _setup(as_admin)
    r = as_admin.post(
        f"/api/v1/registro-farmacologico/{ingreso_id}/esquema",
        json={"medicamento": "Sertralina"},
    )
    assert r.status_code == 422
    errores = r.text.lower()
    assert "dosis" in errores or "frecuencia" in errores


# TC-021-03: CA-3 — fármaco extra-sistema aceptado y etiquetado
def test_farmaco_extra_sistema_aceptado(as_admin):
    ingreso_id, _ = _setup(as_admin)
    r = as_admin.post(
        f"/api/v1/registro-farmacologico/{ingreso_id}/esquema",
        json={
            "medicamento": "Vortioxetina (importado)",
            "dosis": "10 mg",
            "frecuencia": "c/24h",
            "extra_sistema": True,
        },
    )
    assert r.status_code == 201, r.text
    assert r.json()["extra_sistema"] is True


# TC-021-04: historial conserva indicaciones previas (versioning)
def test_nueva_indicacion_no_borra_la_previa(as_admin):
    ingreso_id, _ = _setup(as_admin)
    as_admin.post(
        f"/api/v1/registro-farmacologico/{ingreso_id}/esquema",
        json={"medicamento": "Sertralina", "dosis": "50 mg", "frecuencia": "c/24h"},
    )
    as_admin.post(
        f"/api/v1/registro-farmacologico/{ingreso_id}/esquema",
        json={"medicamento": "Clonazepam", "dosis": "0.5 mg", "frecuencia": "c/24h"},
    )
    r = as_admin.get(f"/api/v1/registro-farmacologico/{ingreso_id}/esquema")
    assert r.status_code == 200
    medicamentos = [i["medicamento"] for i in r.json()]
    assert "Sertralina" in medicamentos
    assert "Clonazepam" in medicamentos


# TC-021-05: Auditor no puede agregar indicación → 403
def test_auditor_puede_agregar_indicacion(as_auditor, as_admin):
    # CA-012 (QA 25-11): perfiles acumulativos; antes este rol recibía 403.
    ingreso_id, _ = _setup(as_admin)
    r = as_auditor.post(
        f"/api/v1/registro-farmacologico/{ingreso_id}/esquema",
        json={"medicamento": "Sertralina", "dosis": "50 mg", "frecuencia": "c/24h"},
    )
    assert r.status_code in (200, 201, 204), r.text


# TC-021-05: Auditor puede leer el esquema → 200
def test_auditor_puede_leer_esquema(as_auditor, as_admin):
    ingreso_id, _ = _setup(as_admin)
    as_admin.post(
        f"/api/v1/registro-farmacologico/{ingreso_id}/esquema",
        json={"medicamento": "Sertralina", "dosis": "50 mg", "frecuencia": "c/24h"},
    )
    r = as_auditor.get(f"/api/v1/registro-farmacologico/{ingreso_id}/esquema")
    assert r.status_code == 200


@pytest.mark.parametrize("recurso", ["recetas", "esquema", "seguimiento"])
def test_ingreso_sin_registro_farmacologico_lista_vacia(as_admin, recurso):
    """Un ingreso recién creado aún no tiene registro farmacológico: no es un error."""
    r = as_admin.post(
        "/api/v1/ingresos",
        json={
            "rut": "5.126.663-3",
            "nombre": "Paciente sin registro",
            "sexo": "F",
            "edad": 30,
            "region": "Maule",
            "diagnostico": "F32",
            "tipo_derivacion": "DIAT",
            "tipo_ingreso": "convenio",
            "modelo_tratamiento": "ambulatorio",
            "fecha_ingreso": "2026-06-10",
        },
    )
    assert r.status_code == 201, r.text

    lista = as_admin.get(f"/api/v1/registro-farmacologico/{r.json()['id']}/{recurso}")

    assert lista.status_code == 200
    assert lista.json() == []


@pytest.mark.parametrize("recurso", ["recetas", "esquema", "seguimiento"])
def test_un_ingreso_inexistente_sigue_siendo_404(as_admin, recurso):
    assert as_admin.get(f"/api/v1/registro-farmacologico/999999/{recurso}").status_code == 404


# QA Pilar 23-10: el esquema muestra primero las vigentes y la más reciente arriba
def test_esquema_vigentes_primero_y_mas_reciente_arriba(as_admin, db_session):
    from app.models.farmacos import EsquemaIndicacion

    ingreso_id, _ = _setup(as_admin)
    ids = []
    for med in ("Sertralina", "Clonazepam", "Quetiapina"):
        r = as_admin.post(
            f"/api/v1/registro-farmacologico/{ingreso_id}/esquema",
            json={"medicamento": med, "dosis": "50 mg", "frecuencia": "c/24h"},
        )
        ids.append(r.json()["id"])
    db_session.get(EsquemaIndicacion, ids[2]).vigente = False
    db_session.commit()
    r = as_admin.get(f"/api/v1/registro-farmacologico/{ingreso_id}/esquema")
    assert [i["medicamento"] for i in r.json()] == ["Clonazepam", "Sertralina", "Quetiapina"]
