"""Q-018 (QA 25-11): nueva DIEP → folio nuevo sin perder los registros del anterior."""
from datetime import date

from app.models.licencia import LicenciaMedica
from tests.test_ingreso_completar_borrador import _payload


def _ingreso(cliente, rut="12.345.678-5", folio="F-Q18-1"):
    r = cliente.post("/api/v1/ingresos", json=_payload(rut=rut, nombre="Ana Q18", folio=folio))
    assert r.status_code == 201, r.text
    return r.json()


def test_nuevo_folio_cierra_el_anterior_y_conserva_sus_registros(as_admin, db_session):
    ing = _ingreso(as_admin)
    db_session.add(LicenciaMedica(
        ingreso_id=ing["id"], tipo_lm="1", tipo_reposo="total", cantidad_dias=10, origen="sistema",
        fecha_inicio=date(2026, 9, 1), fecha_termino=date(2026, 9, 10), fecha_emision=date(2026, 9, 1),
        inicio_reposo=date(2026, 9, 1), fin_reposo=date(2026, 9, 10), diagnostico="F32",
    ))
    db_session.commit()

    r = as_admin.post(f"/api/v1/ingresos/{ing['id']}/nuevo-folio", json={
        "folio": "F-Q18-2", "fecha_ingreso": "2026-11-20", "fecha_diep_diat": "2026-11-18",
    })
    assert r.status_code == 201, r.text
    nuevo = r.json()
    assert nuevo["folio"] == "F-Q18-2" and nuevo["paciente_id"] == ing["paciente_id"]
    assert nuevo["estado"] == "activo" and nuevo["tipo_derivacion"] == "DIEP"

    vista = as_admin.get(f"/api/v1/pacientes/{ing['paciente_id']}/vista-360").json()
    folios = {i["folio"]: i for i in vista["ingresos"]}
    assert set(folios) == {"F-Q18-1", "F-Q18-2"}
    assert folios["F-Q18-1"]["estado"] == "cerrado"
    assert folios["F-Q18-1"]["motivo_cierre"] == "nueva_diep"

    # La licencia sigue en el folio anterior; el nuevo parte limpio.
    assert len(as_admin.get(f"/api/v1/ingresos/{ing['id']}/licencias").json()) == 1
    assert as_admin.get(f"/api/v1/ingresos/{nuevo['id']}/licencias").json() == []


def test_nuevo_folio_automatico_y_folio_repetido(as_admin):
    ing = _ingreso(as_admin, rut="11.111.111-1", folio="F-Q18-3")
    r = as_admin.post(f"/api/v1/ingresos/{ing['id']}/nuevo-folio", json={"fecha_ingreso": "2026-11-20"})
    assert r.status_code == 201, r.text
    assert r.json()["folio"] not in ("", "F-Q18-3")
    r = as_admin.post(f"/api/v1/ingresos/{ing['id']}/nuevo-folio",
                      json={"folio": "F-Q18-3", "fecha_ingreso": "2026-11-21"})
    assert r.status_code == 409


def test_cerrar_reabrir_y_nuevo_folio(as_admin, as_coordinacion):
    ing = _ingreso(as_coordinacion, rut="22.222.222-2", folio="F-Q18-10")
    url = f"/api/v1/ingresos/{ing['id']}"
    r = as_coordinacion.patch(f"{url}/estado", json={"estado": "cerrado", "motivo_cierre": "abandono"})
    assert r.status_code == 200, r.text
    # Cerrado: no pasa a un folio nuevo sin reabrir.
    assert as_coordinacion.post(f"{url}/nuevo-folio", json={"fecha_ingreso": "2026-11-20"}).status_code == 409
    r = as_coordinacion.patch(f"{url}/estado", json={"estado": "activo", "motivo_reapertura": "nueva DIEP"})
    assert r.status_code == 200, r.text
    # La fecha del folio nuevo no puede ser anterior a la del actual.
    assert as_coordinacion.post(f"{url}/nuevo-folio", json={"fecha_ingreso": "2020-01-01"}).status_code == 422
    r = as_coordinacion.post(f"{url}/nuevo-folio", json={"folio": "F-Q18-11", "fecha_ingreso": "2026-11-20"})
    assert r.status_code == 201, r.text
    assert r.json()["ingreso_anterior_id"] == ing["id"]
    # El folio anterior ya tiene sucesor (y además quedó cerrado).
    assert as_coordinacion.post(f"{url}/nuevo-folio", json={"fecha_ingreso": "2026-11-21"}).status_code == 409
    historial = as_coordinacion.get(f"{url}/cierres").json()
    assert [h["motivo_cierre"] for h in historial][:2] == ["nueva_diep", "abandono"]
