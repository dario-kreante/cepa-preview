"""CA-012 (QA 25-11): perfiles acumulativos — Auditor incluye Administrativo; Coordinación
incluye Auditor y Administrativo; Superadmin, todo."""
import pytest

from app.auth.deps import roles_efectivos, tiene_rol


@pytest.mark.parametrize(
    ("rol", "pedido", "esperado"),
    [
        ("Administrativo", "Administrativo", True),
        ("Administrativo", "Auditor", False),
        ("Administrativo", "Coordinacion", False),
        ("Auditor", "Administrativo", True),
        ("Auditor", "Auditor", True),
        ("Auditor", "Coordinacion", False),
        ("Coordinacion", "Administrativo", True),
        ("Coordinacion", "Auditor", True),
        ("Superadmin", "Coordinacion", True),
    ],
)
def test_tiene_rol(rol, pedido, esperado):
    assert tiene_rol(rol, pedido) is esperado


def test_roles_efectivos():
    assert roles_efectivos("Coordinacion") == {"Coordinacion", "Auditor", "Administrativo"}
    assert roles_efectivos("Desconocido") == {"Desconocido"}


def test_auditor_hace_tareas_administrativas_sin_cambiar_de_usuario(as_auditor):
    r = as_auditor.post("/api/v1/ingresos", json={
        "rut": "11.111.111-1", "nombre": "Ana CA012", "sexo": "F", "edad": 30, "region": "Maule",
        "tipo_derivacion": "DIAT", "tipo_ingreso": "convenio", "fecha_ingreso": "2026-11-01",
    })
    assert r.status_code == 201, r.text


def test_coordinacion_escribe_en_ept_que_antes_era_solo_administrativo(as_coordinacion, ingreso_fixture):
    from tests.test_ept_caso_api import _payload

    r = as_coordinacion.post("/api/v1/casos-ept", json=_payload(ingreso_fixture.id))
    assert r.status_code == 201, r.text
