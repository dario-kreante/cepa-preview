"""QA-013 (QA 25-11): planilla mensual de retiros de Externalizado y su cruce. Datos inventados."""
import io
from datetime import date

from openpyxl import Workbook, load_workbook

from app.models.paciente import Paciente
from app.services.retiros_externalizado import leer_planilla, mismo_medicamento, normalizar_rut
from tests.test_reporte_farmacos_convenio import PERIODO, URL, _items, _receta, _registro


def _xlsx(filas, encabezado=("RUT", "Paciente", "Medicamento", "Cantidad", "Fecha de retiro")) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.append(["Planilla Externalizado mayo"])  # título antes del encabezado
    ws.append(list(encabezado))
    for f in filas:
        ws.append(list(f))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _rut(db, reg):
    from app.models.ingreso import Ingreso

    return db.get(Paciente, db.get(Ingreso, reg.ingreso_id).paciente_id).rut


def _subir(cliente, contenido, mes="2031-05", nombre="externalizado.xlsx"):
    return cliente.post(f"{URL}/retiros", params={"mes": mes}, files={"file": (nombre, contenido)})


def test_utilidades():
    assert normalizar_rut("21.000.001-2") == "210000012"
    assert mismo_medicamento("Sertralina 50 mg", "SERTRALINA COMP 50MG")
    assert not mismo_medicamento("Sertralina", "Quetiapina")
    assert not mismo_medicamento("Comprimidos 50", "comprimidos recubiertos")


def test_lee_xlsx_con_titulo_y_csv():
    r = leer_planilla(_xlsx([("11.111.111-1", "Ana", "Sertralina", 30, date(2031, 5, 3))]), "x.xlsx")
    assert [(f.rut, f.medicamento, f.cantidad, f.fecha_retiro) for f in r.filas] == [
        ("111111111", "Sertralina", 30, date(2031, 5, 3)),
    ]
    csv = "rut;medicamento;cantidad;fecha retiro\n11111111-1;Quetiapina;;\n;sin rut;1;01-05-2031\n".encode()
    r = leer_planilla(csv, "x.csv")
    assert [(f.medicamento, f.fecha_retiro) for f in r.filas] == [("Quetiapina", None)]
    assert len(r.errores) == 1


def test_cruce_retirado_no_retirado_y_parcial(as_coordinacion, db_session):
    reg = _registro(db_session, "Retiros Uno")
    rut = _rut(db_session, reg)
    _receta(db_session, reg, "Sertralina 50 mg", date(2031, 5, 2))
    _receta(db_session, reg, "Quetiapina 25 mg", date(2031, 5, 2))
    _receta(db_session, reg, "Clonazepam 0,5 mg", date(2031, 5, 2))
    _receta(db_session, reg, "Escitalopram 10 mg", date(2031, 5, 2))
    db_session.commit()

    # Antes de subir la planilla: sin estado.
    assert {i["retiro"] for i in _items(as_coordinacion, "Retiros Uno")} == {None}

    r = _subir(as_coordinacion, _xlsx([
        (rut, "Retiros Uno", "SERTRALINA COMP", 30, date(2031, 5, 3)),
        (rut, "Retiros Uno", "Quetiapina", 15, date(2031, 5, 4)),
        (rut, "Retiros Uno", "Quetiapina", None, None),  # segunda entrega no retirada
        (rut, "Retiros Uno", "Clonazepam", None, None),
    ]))
    assert r.status_code == 200, r.text
    assert r.json()["filas_guardadas"] == 4

    estado = {i["farmaco"]: i["retiro"] for i in _items(as_coordinacion, "Retiros Uno")}
    assert estado == {
        "Sertralina 50 mg": "Retirado",
        "Quetiapina 25 mg": "Retiro parcial",
        "Clonazepam 0,5 mg": "No retirado",
        "Escitalopram 10 mg": "No retirado",
    }

    excel = as_coordinacion.get(f"{URL}/excel", params=PERIODO)
    ws = load_workbook(io.BytesIO(excel.content)).active
    enc = [c.value for c in ws[1]]
    assert "Retiro" in enc and "Fecha de retiro" in enc
    assert {"Retirado", "Retiro parcial", "No retirado"} <= {row[enc.index("Retiro")] for row in ws.iter_rows(min_row=2, values_only=True)}


def test_cantidad_menor_a_la_indicada_es_parcial_y_resubir_reemplaza(as_coordinacion, db_session):
    reg = _registro(db_session, "Retiros Dos")
    rut = _rut(db_session, reg)
    _receta(db_session, reg, "Sertralina", date(2031, 5, 10))
    db_session.commit()
    enc = ("RUT", "Medicamento", "Cantidad indicada", "Cantidad", "Fecha retiro")
    _subir(as_coordinacion, _xlsx([(rut, "Sertralina", 30, 10, "12-05-2031")], enc))
    assert _items(as_coordinacion, "Retiros Dos")[0]["retiro"] == "Retiro parcial"

    _subir(as_coordinacion, _xlsx([(rut, "Sertralina", 30, 30, "12-05-2031")], enc))
    [item] = _items(as_coordinacion, "Retiros Dos")
    assert item["retiro"] == "Retirado" and item["retiro_detalle"] == "12-05-2031"
    meses = as_coordinacion.get(f"{URL}/retiros").json()
    assert [(m["mes"], m["filas"]) for m in meses] == [("2031-05", 1)]


def test_planilla_invalida(as_coordinacion):
    r = _subir(as_coordinacion, _xlsx([("1", "x")], ("Nombre", "Otro")))
    assert r.status_code == 422
    assert _subir(as_coordinacion, b"x", nombre="a.pdf").status_code == 415
    assert as_coordinacion.post(f"{URL}/retiros", params={"mes": "2031-13"},
                                files={"file": ("a.xlsx", b"x")}).status_code == 422
