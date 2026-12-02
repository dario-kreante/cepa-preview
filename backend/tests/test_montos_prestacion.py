"""COR-06 (02-12-2026): planilla anual de montos y monto por prestación en el Ambulatorio."""

import io
from datetime import date

import pytest
from openpyxl import Workbook

from app.services.montos_prestacion import leer_planilla
from app.services.retiros_externalizado import PlanillaInvalida
from tests.test_reporte_ambulatorio import PERIODO, _caso, _cita, _filas

URL_MONTOS = "/api/v1/reportes/ambulatorio/montos"


def _xlsx(filas, encabezado=("Código prestación", "Glosa prestación", "Año", "Monto")) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.append(["Montos CEPA"])  # el encabezado puede no estar en la fila 1
    ws.append(list(encabezado))
    for f in filas:
        ws.append(list(f))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _subir(cliente, contenido, anio=2031, nombre="montos.xlsx"):
    return cliente.post(URL_MONTOS, params={"anio": anio}, files={"file": (nombre, contenido)})


def test_lectura_tolerante_y_errores_claros():
    r = leer_planilla(
        _xlsx([
            ("3", "Consulta psicológica", 2031, "$ 25.000"),
            (None, "Control médico tratamiento AT", 2031, 31500),
            ("9", "Otra", 2030, 1000),  # otro año: no se carga
            ("10", None, 2031, "mucho"),  # monto ilegible
            (None, None, 2031, 100),  # sin código ni glosa
        ]),
        "x.xlsx", 2031,
    )
    assert [(f.codigo, f.glosa, f.monto_neto) for f in r.filas] == [
        ("3", "Consulta psicológica", 25000),
        (None, "Control médico tratamiento AT", 31500),
    ]
    assert any("otro año" in e for e in r.errores)
    assert any("Fila 6" in e for e in r.errores)
    assert any("Fila 7" in e for e in r.errores)
    # CSV con «;» y sin columna de año (vale el año elegido al subir).
    [f] = leer_planilla("Glosa;Valor\nPsicología;12.345,50\n".encode("cp1252"), "x.csv", 2031).filas
    assert (f.glosa, f.monto_neto) == ("Psicología", 12345)
    with pytest.raises(PlanillaInvalida, match="Monto"):
        leer_planilla(b"Codigo;Glosa\n3;Psicologia\n", "x.csv", 2031)


def test_ambulatorio_muestra_el_monto_por_codigo_o_glosa(as_coordinacion, db_session):
    ing = _caso(db_session, nombre="Amb Montos")
    _cita(
        db_session, ing, date(2031, 3, 6), especialidad="Psicología",
        salutem={"prestaciones": [
            {"id": 1, "codigo": "3", "nombre": "Consulta psicológica tratamiento"},
            {"id": 2, "codigo": "15", "nombre": "Control médico tratamiento AT"},
        ]},
    )
    ing2 = _caso(db_session, nombre="Amb Sin Monto")
    _cita(db_session, ing2, date(2031, 3, 7), especialidad="Psiquiatría")
    db_session.commit()

    [f] = _filas(as_coordinacion, "Amb Montos")
    assert f["monto_neto"] is None  # sin planilla: vacío

    r = _subir(as_coordinacion, _xlsx([
        ("3", "Consulta psicológica tratamiento", 2031, 25000),
        (None, "Control medico tratamiento AT", 2031, 31500),  # solo glosa, sin tilde
    ]))
    assert r.status_code == 200, r.text
    assert r.json()["filas_guardadas"] == 2

    [f] = _filas(as_coordinacion, "Amb Montos")
    assert f["monto_neto"] == 25000 + 31500  # «15» no está por código, sí por glosa
    [g] = _filas(as_coordinacion, "Amb Sin Monto")
    assert g["monto_neto"] is None  # prestación sin monto: vacío

    # Subir de nuevo el año lo reemplaza; otro año no se aplica a atenciones de 2031.
    assert _subir(as_coordinacion, _xlsx([("3", "x", 2032, 1)]), anio=2032).status_code == 200
    assert _subir(as_coordinacion, _xlsx([("3", "x", 2031, 20000)])).status_code == 200
    [f] = _filas(as_coordinacion, "Amb Montos")
    assert f["monto_neto"] is None  # ahora falta el monto de «15»
    anios = as_coordinacion.get(URL_MONTOS).json()
    assert [(a["anio"], a["filas"]) for a in anios] == [(2032, 1), (2031, 1)]


def test_planilla_invalida_da_422(as_coordinacion):
    r = _subir(as_coordinacion, b"Codigo;Glosa\n3;Psicologia\n", nombre="m.csv")
    assert r.status_code == 422
    assert "Monto" in r.json()["detail"]
    assert _subir(as_coordinacion, b"x", nombre="m.pdf").status_code == 415


def test_solo_coordinacion_sube_montos(as_auditor):
    assert _subir(as_auditor, _xlsx([("3", "x", 2031, 1)])).status_code == 403
    assert as_auditor.get(URL_MONTOS).status_code == 200
    assert as_auditor.get("/api/v1/reportes/ambulatorio", params=PERIODO).status_code == 200
