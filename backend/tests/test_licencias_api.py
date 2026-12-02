"""TC-121-03, TC-121-04 — Recurso Licencias: historial y días acumulados.

Adaptado al modelo real LicenciaMedica (EPIC-07):
  - campos: tipo_lm, tipo_reposo, fecha_inicio, fecha_termino, fecha_emision,
             inicio_reposo, fin_reposo, cantidad_dias, diagnostico, anulada
  - calcular_acumulado recibe ingreso_id (no folio).
"""

import pytest


@pytest.fixture
def folio_con_licencias(as_admin, db_session):
    """Crea un ingreso y licencias médicas asociadas directamente en la BD de test."""
    from datetime import date

    from app.models.ingreso import Ingreso
    from app.models.paciente import Paciente

    # Crear paciente e ingreso
    p = Paciente(rut="9998887779", nombre="Test Licencia", sexo="F", edad=40, region="Maule")
    db_session.add(p)
    db_session.flush()
    ing = Ingreso(
        paciente_id=p.id,
        folio="F-2026-LIC1",
        folio_manual=True,
        fecha_ingreso=date(2026, 6, 1),
        tipo_derivacion="DIAT",
        tipo_ingreso="convenio",
        modelo_tratamiento="ambulatorio",
        diagnostico="x",
        estado="activo",
    )
    db_session.add(ing)
    db_session.flush()

    try:
        from app.models.licencia import LicenciaMedica

        l1 = LicenciaMedica(
            ingreso_id=ing.id,
            tipo_lm="1",
            tipo_reposo="total",
            fecha_inicio=date(2026, 5, 1),
            fecha_termino=date(2026, 5, 15),
            fecha_emision=date(2026, 4, 30),
            inicio_reposo=date(2026, 5, 1),
            fin_reposo=date(2026, 5, 15),
            cantidad_dias=15,
            diagnostico="F41.1",
            anulada=False,
        )
        l2 = LicenciaMedica(
            ingreso_id=ing.id,
            tipo_lm="1",
            tipo_reposo="total",
            fecha_inicio=date(2026, 5, 20),
            fecha_termino=date(2026, 5, 29),
            fecha_emision=date(2026, 5, 19),
            inicio_reposo=date(2026, 5, 20),
            fin_reposo=date(2026, 5, 29),
            cantidad_dias=10,
            diagnostico="F41.1",
            anulada=False,
        )
        db_session.add_all([l1, l2])
        db_session.flush()
        return {"folio": "F-2026-LIC1", "dias_esperados": 25}
    except ImportError:
        pytest.skip("EPIC-07 (modelo LicenciaMedica) no está disponible")


def test_licencias_historial_y_acumulado(as_admin, folio_con_licencias):
    """TC-121-03: consultar licencias devuelve historial completo y total de días."""
    folio = folio_con_licencias["folio"]
    dias_esperados = folio_con_licencias["dias_esperados"]

    r = as_admin.get(f"/api/v1/licencias/folio/{folio}")
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    assert "historial" in cuerpo
    assert "dias_acumulados" in cuerpo
    assert cuerpo["dias_acumulados"] == dias_esperados
    assert len(cuerpo["historial"]) == 2


# COMP-2609-04: el listado trae todo lo que muestra la pantalla, sin pedir detalle por fila
def test_licencias_listado_trae_campos_de_la_tabla(as_admin, folio_con_licencias, db_session):
    from app.models.ingreso import Ingreso

    folio = folio_con_licencias["folio"]
    ingreso_id = db_session.query(Ingreso).filter(Ingreso.folio == folio).one().id

    r = as_admin.get(f"/api/v1/licencias/folio/{folio}")
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    assert cuerpo["ingreso_id"] == ingreso_id
    fila = cuerpo["historial"][0]
    for campo in ("folio_lm", "tipo_reposo", "eeag_gaf", "envio_isl", "ingreso_id"):
        assert campo in fila, f"falta {campo} en el historial"
    assert fila["tipo_reposo"] == "total"
    assert fila["envio_isl"] == "pendiente"
    assert fila["ingreso_id"] == ingreso_id


def test_licencias_folio_inexistente_devuelve_404(as_admin):
    """TC-121-04: folio sin licencias → 404."""
    r = as_admin.get("/api/v1/licencias/folio/F-9999-0000")
    assert r.status_code == 404


def test_auditor_puede_consultar_licencias(as_auditor, as_admin, folio_con_licencias):
    """Auditor tiene permiso de lectura."""
    folio = folio_con_licencias["folio"]
    r = as_auditor.get(f"/api/v1/licencias/folio/{folio}")
    assert r.status_code == 200


def test_sin_token_licencias_devuelve_401(client):
    r = client.get("/api/v1/licencias/folio/F-2026-0001")
    assert r.status_code == 401


def test_licencia_recien_creada_se_ve_en_modulo_y_ficha(as_admin, folio_con_licencias, db_session):
    """QA 23-11: una licencia recién creada aparece en el listado del folio (módulo) y en el
    del ingreso (ficha), en el mismo orden por fecha de inicio."""
    folio = folio_con_licencias["folio"]
    ingreso_id = as_admin.get(f"/api/v1/licencias/folio/{folio}").json()["ingreso_id"]

    r = as_admin.post("/api/v1/licencias", json={
        "ingreso_id": ingreso_id, "tipo_lm": "1", "tipo_reposo": "total",
        "fecha_inicio": "2026-04-01", "fecha_termino": "2026-04-10", "fecha_emision": "2026-04-01",
        "inicio_reposo": "2026-04-01", "fin_reposo": "2026-04-10", "cantidad_dias": 10,
        "diagnostico": "F32", "origen": "sistema",
    })
    assert r.status_code == 201, r.text
    nueva = r.json()["id"]

    modulo = as_admin.get(f"/api/v1/licencias/folio/{folio}").json()["historial"]
    ficha = as_admin.get(f"/api/v1/ingresos/{ingreso_id}/licencias").json()
    assert [lic["id"] for lic in modulo] == [lic["id"] for lic in ficha]
    assert modulo[0]["id"] == nueva  # la más antigua primero, igual que la ficha
    assert [lic["fecha_inicio"] for lic in modulo] == sorted(lic["fecha_inicio"] for lic in modulo)


# ── Q-019: filtros sin buscar paciente ───────────────────────────────────────


@pytest.fixture
def dos_pacientes_con_licencias(db_session):
    from datetime import date

    from app.models.ingreso import Ingreso
    from app.models.licencia import LicenciaMedica
    from app.models.paciente import Paciente

    def lic(ing_id, tipo, reposo, inicio, **extra):
        return LicenciaMedica(
            ingreso_id=ing_id, tipo_lm=tipo, tipo_reposo=reposo, fecha_inicio=inicio,
            fecha_termino=inicio, fecha_emision=inicio, inicio_reposo=inicio, fin_reposo=inicio,
            cantidad_dias=1, diagnostico="F41.1", **extra,
        )

    ids = []
    for i, nombre in enumerate(["Ana Q19", "Beto Q19"]):
        p = Paciente(rut=f"1919191{i}-K", nombre=nombre)
        db_session.add(p)
        db_session.flush()
        ing = Ingreso(
            paciente_id=p.id, folio=f"F-Q19-{i}", folio_manual=True, fecha_ingreso=date(2026, 6, 1),
            tipo_derivacion="DIAT", tipo_ingreso="convenio", diagnostico="x",
        )
        db_session.add(ing)
        db_session.flush()
        ids.append(ing.id)
    db_session.add_all([
        lic(ids[0], "1", "total", date(2026, 5, 1)),
        lic(ids[0], "6", "parcial", date(2026, 6, 1), envio_isl="enviado"),
        lic(ids[1], "1", "parcial", date(2026, 7, 1)),
        lic(ids[1], "1", "total", date(2026, 8, 1), anulada=True),
    ])
    db_session.commit()


def test_listado_global_filtra_por_tipo_sin_paciente(as_admin, dos_pacientes_con_licencias):
    resp = as_admin.get("/api/v1/licencias", params={"tipo_lm": "1"})
    assert resp.status_code == 200
    body = resp.json()
    # La anulada no cuenta; las más recientes primero; trae paciente y folio.
    assert body["total"] == 2
    assert [(i["paciente_nombre"], i["folio"]) for i in body["items"]] == [
        ("Beto Q19", "F-Q19-1"), ("Ana Q19", "F-Q19-0"),
    ]


def test_listado_global_combina_filtros(as_admin, dos_pacientes_con_licencias):
    r = as_admin.get("/api/v1/licencias", params={"tipo_reposo": "parcial", "envio_isl": "pendiente"})
    assert [i["paciente_nombre"] for i in r.json()["items"]] == ["Beto Q19"]
    r = as_admin.get("/api/v1/licencias", params={"envio_isl": "enviado"})
    assert [i["tipo_lm"] for i in r.json()["items"]] == ["6"]


def test_listado_global_valor_invalido_422(as_admin):
    assert as_admin.get("/api/v1/licencias", params={"tipo_reposo": "nada"}).status_code == 422
