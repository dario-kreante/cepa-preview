"""TC-121-02, TC-121-05 — Fichas clínicas bidireccionales (push/pull).

D12: el CEPA recibe datos de SALUTEM (pull) y los persiste localmente;
nunca escribe de vuelta a SALUTEM. Los sistemas externos pueden enviar
datos (push) que el CEPA persiste en su dominio.
"""

import pytest


@pytest.fixture
def ingreso_existente(as_admin):
    r = as_admin.post(
        "/api/v1/ingresos",
        json={
            "rut": "7.876.543-7",
            "nombre": "María Ficha",
            "sexo": "F",
            "edad": 28,
            "region": "Maule",
            "diagnostico": "Ansiedad generalizada",
            "tipo_derivacion": "DIEP",
            "tipo_ingreso": "convenio",
            "modelo_tratamiento": "ambulatorio",
            "fecha_ingreso": "2026-06-10",
        },
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_push_ficha_clinica_persiste_en_cepa(as_admin, ingreso_existente):
    """TC-121-02 (push): sistema externo envía datos clínicos → 201 y persistidos."""
    folio = ingreso_existente["folio"]
    payload = {
        "folio": folio,
        "origen": "SAM",
        "contenido": {"diagnostico": "F41.1", "sesiones": 5, "nota_clinica": "Evolución estable"},
    }
    r = as_admin.post("/api/v1/fichas-clinicas", json=payload)
    assert r.status_code == 201, r.text
    cuerpo = r.json()
    assert cuerpo["folio"] == folio
    assert cuerpo["origen"] == "SAM"


def test_pull_ficha_clinica_devuelve_datos(as_admin, ingreso_existente):
    """TC-121-02 (pull): sistema externo solicita datos clínicos → 200."""
    folio = ingreso_existente["folio"]
    # Crear ficha primero (push)
    as_admin.post(
        "/api/v1/fichas-clinicas",
        json={"folio": folio, "origen": "SAM", "contenido": {"nota": "Primera atención"}},
    )
    # Luego pull
    r = as_admin.get(f"/api/v1/fichas-clinicas/{folio}")
    assert r.status_code == 200
    fichas = r.json()
    assert isinstance(fichas, list)
    assert len(fichas) >= 1
    assert fichas[0]["folio"] == folio


def test_pull_salutem_no_escribe_sobre_salutem(as_admin, ingreso_existente, monkeypatch):
    """TC-121-05: pull desde SALUTEM persiste localmente; no llama a métodos de escritura."""
    from tests.test_salutem_no_escribe import _SalutemWriteGuardMock

    guard = _SalutemWriteGuardMock()
    monkeypatch.setattr(
        "app.services.ficha_clinica.get_salutem_client",
        lambda: guard,
    )
    folio = ingreso_existente["folio"]
    r = as_admin.post(
        "/api/v1/fichas-clinicas/pull-salutem",
        json={"folio": folio},
    )
    # 200 o 404 (SALUTEM stub devuelve None); lo crucial es que no hubo escritura
    assert r.status_code in (200, 404)
    # Si guard hubiera disparado AssertionError, el endpoint habría devuelto 500


class _ClienteQueFalla:
    """Cliente SALUTEM cuyo primer paso (resolver el RUT) lanza el error dado."""

    def __init__(self, error):
        self._error = error

    def resolver_persona(self, rut):
        raise self._error


def test_pull_salutem_con_rut_rechazado_responde_422_y_no_500(
    as_admin, ingreso_existente, monkeypatch
):
    """SALUTEM rechaza el RUT del paciente: es un dato a corregir, no una caída.

    Visto en la VM de UTalca el 15-09-2026 con un paciente real de Oracle.
    """
    from app.integrations.salutem.errors import error_desde_codigo

    monkeypatch.setattr(
        "app.services.ficha_clinica.get_salutem_client",
        lambda: _ClienteQueFalla(error_desde_codigo("ERROR_IDENTIFICACION_NO_VALIDA")),
    )
    r = as_admin.post(
        "/api/v1/fichas-clinicas/pull-salutem",
        json={"folio": ingreso_existente["folio"]},
    )
    assert r.status_code == 422, r.text
    assert "RUT" in r.json()["detail"]


def test_pull_salutem_caido_responde_503(as_admin, ingreso_existente, monkeypatch):
    """Si SALUTEM no responde, el CEPA lo dice como servicio no disponible."""
    from app.integrations.salutem.errors import SalutemUnavailableError

    monkeypatch.setattr(
        "app.services.ficha_clinica.get_salutem_client",
        lambda: _ClienteQueFalla(SalutemUnavailableError("timeout")),
    )
    r = as_admin.post(
        "/api/v1/fichas-clinicas/pull-salutem",
        json={"folio": ingreso_existente["folio"]},
    )
    assert r.status_code == 503, r.text


def test_ficha_folio_inexistente_devuelve_404(as_admin):
    """TC-121-04: folio no registrado → 404."""
    r = as_admin.get("/api/v1/fichas-clinicas/F-9999-0000")
    assert r.status_code == 404


def test_auditor_puede_leer_fichas(as_auditor, as_admin, ingreso_existente):
    """Auditor tiene permiso de lectura sobre fichas clínicas."""
    folio = ingreso_existente["folio"]
    as_admin.post(
        "/api/v1/fichas-clinicas",
        json={"folio": folio, "origen": "SALUTEM", "contenido": {"sesion": 1}},
    )
    r = as_auditor.get(f"/api/v1/fichas-clinicas/{folio}")
    assert r.status_code == 200


def test_auditor_puede_hacer_push(as_auditor, ingreso_existente):
    # CA-012 (QA 25-11): perfiles acumulativos; antes este rol recibía 403.
    """TC-121-06: Auditor (solo lectura) no puede hacer push de ficha → 403."""
    folio = ingreso_existente["folio"]
    r = as_auditor.post(
        "/api/v1/fichas-clinicas",
        json={"folio": folio, "origen": "SAM", "contenido": {}},
    )
    assert r.status_code != 403


def test_pull_fichas_ordenadas_de_la_mas_reciente_a_la_mas_antigua(as_admin, ingreso_existente):
    """QA Pilar 23-10: las atenciones SALUTEM se listan por citaFecha descendente."""
    folio = ingreso_existente["folio"]
    for fecha in ("2025-03-01T10:00:00", "2026-10-20T09:00:00", "2022-01-05T08:00:00", None):
        contenido = {"nota": "x"} if fecha is None else {"citaFecha": fecha}
        as_admin.post(
            "/api/v1/fichas-clinicas",
            json={"folio": folio, "origen": "SALUTEM", "contenido": contenido},
        )
    r = as_admin.get(f"/api/v1/fichas-clinicas/{folio}")
    fechas = [f["contenido"].get("citaFecha") for f in r.json()]
    assert fechas == ["2026-10-20T09:00:00", "2025-03-01T10:00:00", "2022-01-05T08:00:00", None]
