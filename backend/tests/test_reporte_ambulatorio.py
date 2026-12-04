"""Reporte «Ambulatorio» en formato de la plataforma ISL (QA del 23-11-2026).

Una fila por atención realizada con región, código región, comuna, código comuna (CUT), la
orden ODA/OPA de SIGE que cubre la fecha, la prestación de la cita de SALUTEM, la hora y el
folio. Datos de prueba inventados.
"""

import io
from datetime import date, datetime, timezone

from openpyxl import load_workbook

from app.models.cita import Cita
from app.models.ingreso import Ingreso
from app.models.oda import Oda
from app.models.paciente import Paciente
from app.models.salutem_copia import SalutemAtencion, SalutemCita, SalutemPersona

URL = "/api/v1/reportes/ambulatorio"
DESDE, HASTA = date(2031, 3, 1), date(2031, 3, 31)
PERIODO = {"fecha_desde": DESDE.isoformat(), "fecha_hasta": HASTA.isoformat()}
AHORA = datetime(2031, 3, 1, tzinfo=timezone.utc)
_n = 0


def _sig() -> int:
    global _n
    _n += 1
    return _n


def _caso(db, *, nombre, region="Maule", comuna=None, programa="Programa Regular",
          especialidad=None, origen="Convenio ISL Maule") -> Ingreso:
    n = _sig()
    p = Paciente(rut=f"{20_000_000 + n}-5", nombre=nombre, sexo="F", edad=35, region=region, comuna=comuna)
    db.add(p)
    db.flush()
    if origen is not None:  # QA-015: el reporte exige origen Convenio ISL en SALUTEM
        db.add(SalutemPersona(
            salutem_id=7_700_000 + n, rut=p.rut, contenido={"origen": origen},
            hash_contenido="h", visto_primera_vez=AHORA, visto_ultima_vez=AHORA, cambiado_en=AHORA,
        ))
        db.flush()
    ing = Ingreso(
        paciente_id=p.id, folio=f"F-AMB-{n}", folio_manual=True, programa=programa,
        fecha_ingreso=date(2031, 1, 5), tipo_derivacion="DIAT", tipo_ingreso="convenio",
        modelo_tratamiento="ambulatorio", diagnostico="t", estado="activo", especialidad=especialidad,
    )
    db.add(ing)
    db.flush()
    return ing


def _cita(db, ing, fecha, *, estado="realizada", especialidad=None, salutem=None) -> Cita:
    sid = None
    if salutem is not None:
        sid = 8_800_000 + _sig()
        db.add(
            SalutemCita(
                cita_id=sid, persona_id=1, fecha_cita=fecha, contenido=salutem, hash_contenido="h",
                visto_primera_vez=AHORA, visto_ultima_vez=AHORA, cambiado_en=AHORA,
            )
        )
    c = Cita(ingreso_id=ing.id, estado=estado, fecha=fecha, especialidad=especialidad,
             salutem_cita_id=sid, origen="SALUTEM" if sid else "SIGE")
    db.add(c)
    db.flush()
    return c


def _oda(db, ing, ident, inicio, fin, tipo) -> None:
    db.add(Oda(ingreso_id=ing.id, identificador=ident, fecha_registro=inicio,
               fecha_vencimiento=fin, vigente=True, tipo_orden=tipo))
    db.flush()


def _filas(cliente, nombre, **params):
    r = cliente.get(URL, params={**PERIODO, **params})
    assert r.status_code == 200, r.text
    return [i for i in r.json()["items"] if i["nombre"] == nombre]


def test_codigos_cut_desde_la_comuna(as_coordinacion, db_session):
    ing = _caso(db_session, nombre="Amb Talca", region="Maule", comuna="talca")
    _cita(db_session, ing, date(2031, 3, 10))
    db_session.commit()
    [f] = _filas(as_coordinacion, "Amb Talca")
    assert (f["region"], f["codigo_region"], f["comuna"], f["codigo_comuna"]) == (
        "Maule", "07", "Talca", "07101"
    )
    assert f["cantidad"] == 1
    assert f["folio"] == ing.folio
    assert f["programa"] == "Programa Regular"
    assert f["numero_cuenta"] is None and f["monto_total"] is None


def test_codigo_region_desde_la_region_si_la_comuna_no_se_conoce(as_coordinacion, db_session):
    ing = _caso(db_session, nombre="Amb Sin Comuna", region="Magallanes", comuna="Villa Inventada")
    _cita(db_session, ing, date(2031, 3, 11))
    db_session.commit()
    [f] = _filas(as_coordinacion, "Amb Sin Comuna")
    assert (f["region"], f["codigo_region"], f["comuna"], f["codigo_comuna"]) == (
        "Magallanes", "12", "Villa Inventada", None
    )


def test_una_fila_por_atencion_realizada_dentro_del_periodo(as_coordinacion, db_session):
    ing = _caso(db_session, nombre="Amb Varias")
    _cita(db_session, ing, date(2031, 3, 2))
    _cita(db_session, ing, date(2031, 3, 20))
    _cita(db_session, ing, date(2031, 3, 21), estado="inasistencia")
    _cita(db_session, ing, date(2031, 3, 22), estado="agendada")
    _cita(db_session, ing, date(2031, 4, 2))  # fuera del período
    db_session.commit()
    filas = _filas(as_coordinacion, "Amb Varias")
    assert [f["fecha"] for f in filas] == ["2031-03-02", "2031-03-20"]


def test_oda_y_opa_en_su_columna_segun_la_orden_que_cubre_la_fecha(as_coordinacion, db_session):
    ing = _caso(db_session, nombre="Amb Ordenes")
    _oda(db_session, ing, "5550001", date(2031, 3, 1), date(2031, 3, 15), "Ambulatoria")
    _oda(db_session, ing, "5550002", date(2031, 3, 16), date(2031, 3, 31), "OPAEP")
    _cita(db_session, ing, date(2031, 3, 5))
    _cita(db_session, ing, date(2031, 3, 25))
    db_session.commit()
    a, b = _filas(as_coordinacion, "Amb Ordenes")
    assert (a["oda"], a["opa"]) == ("5550001", None)
    assert (b["oda"], b["opa"]) == (None, "5550002")


def test_sin_orden_que_cubra_quedan_vacias(as_coordinacion, db_session):
    ing = _caso(db_session, nombre="Amb Sin Orden")
    _oda(db_session, ing, "5550003", date(2031, 1, 1), date(2031, 1, 31), "Ambulatoria")
    _cita(db_session, ing, date(2031, 3, 5))
    db_session.commit()
    [f] = _filas(as_coordinacion, "Amb Sin Orden")
    assert (f["oda"], f["opa"]) == (None, None)


def test_prestacion_y_hora_desde_la_cita_de_salutem(as_coordinacion, db_session):
    ing = _caso(db_session, nombre="Amb Salutem")
    _cita(
        db_session, ing, date(2031, 3, 6), especialidad="Psicología",
        salutem={
            "citaHoraInicio": "09:30:00",
            "prestaciones": [
                {"id": 1, "codigo": "3", "nombre": "Consulta psicológica tratamiento"},
                {"id": 2, "codigo": "15", "nombre": "Control médico tratamiento AT"},
                {"id": 3, "codigo": "14", "nombre": "Gestión Administrativa"},  # no se paga (QA-015)
            ],
        },
    )
    db_session.commit()
    [f] = _filas(as_coordinacion, "Amb Salutem")
    assert f["codigo_prestacion"] == "3 / 15"
    assert f["glosa_prestacion"] == "Consulta psicológica tratamiento / Control médico tratamiento AT"
    assert f["hora"] == "09:30"


def test_hora_desde_la_atencion_si_la_cita_no_la_trae(as_coordinacion, db_session):
    ing = _caso(db_session, nombre="Amb Atencion")
    c = _cita(db_session, ing, date(2031, 3, 7), especialidad="Médico/a", salutem={})
    db_session.add(
        SalutemAtencion(
            cita_id=c.salutem_cita_id, persona_id=1, fecha_cita=c.fecha,
            contenido={"citaHorarioInicio": "16:00:00"}, hash_contenido="h",
            visto_primera_vez=AHORA, visto_ultima_vez=AHORA, cambiado_en=AHORA,
        )
    )
    db_session.commit()
    [f] = _filas(as_coordinacion, "Amb Atencion")
    assert f["hora"] == "16:00"
    # Sin prestaciones en SALUTEM: la glosa es la especialidad de la cita.
    assert (f["codigo_prestacion"], f["glosa_prestacion"]) == (None, "Médico/a")


def test_sin_salutem_la_glosa_es_la_especialidad_del_ingreso(as_coordinacion, db_session):
    ing = _caso(db_session, nombre="Amb Especialidad", especialidad="Psiquiatría")
    _cita(db_session, ing, date(2031, 3, 8))
    db_session.commit()
    [f] = _filas(as_coordinacion, "Amb Especialidad")
    assert (f["codigo_prestacion"], f["glosa_prestacion"], f["hora"]) == (None, "Psiquiatría", None)


def test_filtros_por_programa_y_region(as_coordinacion, db_session):
    a = _caso(db_session, nombre="Amb Karin", programa="Ley Karin", region="Maule")
    b = _caso(db_session, nombre="Amb Regular Biobio", region="Biobío")
    _cita(db_session, a, date(2031, 3, 9))
    _cita(db_session, b, date(2031, 3, 9))
    db_session.commit()
    assert len(_filas(as_coordinacion, "Amb Karin", programa="ley_karin")) == 1
    assert _filas(as_coordinacion, "Amb Regular Biobio", programa="ley_karin") == []
    assert len(_filas(as_coordinacion, "Amb Regular Biobio", region="Biobío")) == 1
    assert _filas(as_coordinacion, "Amb Karin", region="Biobío") == []


def test_fechas_obligatorias_y_rango_valido(as_coordinacion):
    assert as_coordinacion.get(URL).status_code == 422
    r = as_coordinacion.get(URL, params={"fecha_desde": "2031-03-31", "fecha_hasta": "2031-03-01"})
    assert r.status_code == 422


def test_lectores_como_los_reportes_de_oda(as_auditor, as_admin, client):
    assert as_auditor.get(URL, params=PERIODO).status_code == 200
    assert as_admin.get(URL, params=PERIODO).status_code == 200
    assert client.get(URL, params=PERIODO).status_code == 401


def test_excel_con_el_formato_de_la_plataforma_isl(as_coordinacion, db_session):
    ing = _caso(db_session, nombre="Amb Excel", region="Los Ríos", comuna="Valdivia")
    _oda(db_session, ing, "5550009", date(2031, 3, 1), date(2031, 3, 31), "Ambulatoria")
    _cita(db_session, ing, date(2031, 3, 12), salutem={
        "citaHoraInicio": "10:00:00", "prestaciones": [{"id": 9, "codigo": "6", "nombre": "Control médico"}],
    })
    db_session.commit()
    r = as_coordinacion.get(f"{URL}/excel", params=PERIODO)
    assert r.status_code == 200
    assert "ambulatorio-2031-03-01-2031-03-31.xlsx" in r.headers["content-disposition"]
    ws = load_workbook(io.BytesIO(r.content)).active
    encabezados = [c.value for c in ws[1]]
    assert encabezados[:4] == ["Región", "Código región", "Comuna", "Código comuna"]
    assert encabezados[-5:] == ["Programa", "Observación", "Epetista", "N° entrevistas", "Fechas de entrevista"]
    fila = next(
        [c.value for c in f] for f in ws.iter_rows(min_row=2) if f[8].value == "Amb Excel"
    )
    datos = dict(zip(encabezados, fila))
    # Códigos como número, igual que la planilla del ISL (14 y 14101).
    assert (datos["Región"], datos["Código región"], datos["Comuna"], datos["Código comuna"]) == (
        "Los Ríos", 14, "Valdivia", 14101
    )
    assert datos["ODA"] == "5550009" and datos["OPA"] == "—"
    assert datos["Código prestación"] == "6" and str(datos["Hora"])[:5] == "10:00"  # hora de Excel
    assert datos["Cantidad"] == 1 and datos["Monto total"] == "—"
    assert datos["Folio"] == ing.folio


# ── QA-014 (QA 25-11): prestaciones del Seguimiento EPT ──────────────────────


def test_entrevistas_informe_y_portal_ept_aunque_no_haya_atenciones(as_coordinacion, db_session):
    from app.models.ept import CasoEpt, EntrevistaEpt, PlazoEpt

    ing = _caso(db_session, nombre="Amb EPT", region="Biobío", comuna="Concepción")
    caso = CasoEpt(
        ingreso_id=ing.id, mes="2031-03", fecha_ingreso_ept=date(2031, 2, 20),
        nombre_trabajador="Amb EPT", rut_trabajador="20000000-5", region_trabajador="Biobío",
        eista="Ana", factor_riesgo="sobrecarga", informe_realizado=True, portal_peritaje=True,
    )
    db_session.add(caso)
    db_session.flush()
    db_session.add_all([
        EntrevistaEpt(caso_ept_id=caso.id, fecha=date(2031, 3, 4)),
        EntrevistaEpt(caso_ept_id=caso.id, fecha=date(2031, 3, 11)),
        EntrevistaEpt(caso_ept_id=caso.id, fecha=date(2031, 2, 25)),  # fuera del período
        PlazoEpt(caso_ept_id=caso.id, fecha_envio=date(2031, 3, 15), fecha_entrega_isl=date(2031, 3, 18)),
    ])
    db_session.commit()

    filas = _filas(as_coordinacion, "Amb EPT")
    assert [
        (f["fecha"], f["codigo_prestacion"], f["glosa_prestacion"], f["cantidad"], f["origen"])
        for f in filas
    ] == [
        ("2031-03-11", "CISL3001002", "EVALUACIÓN DE PUESTO DE TRABAJO", 2, "EPT"),
        ("2031-03-15", "CISL0103003", "INFORME DE EPT", 1, "EPT"),
        ("2031-03-18", None, "PORTAL PERITAJE", 1, "EPT"),
    ]
    assert {f["folio"] for f in filas} == {ing.folio}
    assert filas[0]["codigo_region"] == "08"
    # QA-014 (Pilar 04-12): epetista, N° de entrevistas y sus fechas en las filas EPT.
    assert {(f["epetista"], f["num_entrevistas"], f["fechas_entrevista"]) for f in filas} == {
        ("Ana", 3, "25-02-2031, 04-03-2031, 11-03-2031")
    }


def test_informe_no_realizado_no_sale(as_coordinacion, db_session):
    from app.models.ept import CasoEpt, PlazoEpt

    ing = _caso(db_session, nombre="Amb EPT No")
    caso = CasoEpt(
        ingreso_id=ing.id, mes="2031-03", fecha_ingreso_ept=date(2031, 2, 20),
        nombre_trabajador="x", rut_trabajador="20000000-5", region_trabajador="Maule",
        eista="Ana", factor_riesgo="sobrecarga", informe_realizado=False,
    )
    db_session.add(caso)
    db_session.flush()
    db_session.add(PlazoEpt(caso_ept_id=caso.id, fecha_envio=date(2031, 3, 15)))
    db_session.commit()
    assert _filas(as_coordinacion, "Amb EPT No") == []


def test_obstaculizacion_va_con_el_envio_del_informe(as_coordinacion, db_session):
    from app.models.ept import CasoEpt, PlazoEpt

    ing = _caso(db_session, nombre="Amb Obst")
    caso = CasoEpt(
        ingreso_id=ing.id, mes="2031-03", fecha_ingreso_ept=date(2031, 2, 20),
        nombre_trabajador="x", rut_trabajador="20000000-5", region_trabajador="Maule",
        eista="Ana", factor_riesgo="sobrecarga", obstaculizaciones="Empresa no entrega insumos",
    )
    db_session.add(caso)
    db_session.flush()
    db_session.add(PlazoEpt(caso_ept_id=caso.id, fecha_envio=date(2031, 3, 15)))
    db_session.commit()
    assert [(f["glosa_prestacion"], f["fecha"]) for f in _filas(as_coordinacion, "Amb Obst")] == [
        ("OBSTACULIZACIÓN", "2031-03-15"),
    ]


# ── QA-015 (QA 25-11): solo atendidos ISL, sin particulares ni prestaciones no pagadas ──


def test_solo_origen_convenio_isl(as_coordinacion, db_session):
    isl = _caso(db_session, nombre="Amb ISL", origen="Convenio ISL Biobio")
    esp = _caso(db_session, nombre="Amb Espontanea", origen="Consulta Espontánea")
    sin = _caso(db_session, nombre="Amb Sin Salutem", origen=None)
    for ing in (isl, esp, sin):
        _cita(db_session, ing, date(2031, 3, 10))
    db_session.commit()
    assert len(_filas(as_coordinacion, "Amb ISL")) == 1
    assert _filas(as_coordinacion, "Amb Espontanea") == []
    assert _filas(as_coordinacion, "Amb Sin Salutem") == []


def test_sin_financiador_particular(as_coordinacion, db_session):
    ing = _caso(db_session, nombre="Amb Financiador")
    _cita(db_session, ing, date(2031, 3, 10), salutem={"financiadorNombre": "PARTICULAR"})
    _cita(db_session, ing, date(2031, 3, 11), salutem={"financiadorNombre": "CONVENIO ISL"})
    db_session.commit()
    assert [f["fecha"] for f in _filas(as_coordinacion, "Amb Financiador")] == ["2031-03-11"]


def test_sin_prestaciones_que_no_se_pagan(as_coordinacion, db_session):
    ing = _caso(db_session, nombre="Amb Pagadas")
    _cita(db_session, ing, date(2031, 3, 10), salutem={"prestaciones": [
        {"codigo": "1", "nombre": "Epícrisis Administrativa"}]})
    _cita(db_session, ing, date(2031, 3, 11), salutem={"prestaciones": [
        {"codigo": "2", "nombre": "Contención psicológica"},
        {"codigo": "3", "nombre": "Consulta psicológica acompañamiento"}]})
    _cita(db_session, ing, date(2031, 3, 12), especialidad="Gestión Administrativa")
    _cita(db_session, ing, date(2031, 3, 13), salutem={"prestaciones": [
        {"codigo": "4", "nombre": "Evaluación Médica PAPT"},
        {"codigo": "5", "nombre": "Registro de primera acogida"}]})
    db_session.commit()
    filas = _filas(as_coordinacion, "Amb Pagadas")
    assert [(f["fecha"], f["codigo_prestacion"], f["glosa_prestacion"]) for f in filas] == [
        ("2031-03-11", "3", "Consulta psicológica acompañamiento"),
    ]


def test_rut_en_formato_de_la_plantilla_y_excel_igual_a_la_pantalla(as_coordinacion, db_session):
    ing = _caso(db_session, nombre="Amb Rut")
    db_session.get(Paciente, ing.paciente_id).rut = "12.345.678-5"
    db_session.flush()
    db_session.add(SalutemPersona(
        salutem_id=7_799_999, rut="12.345.678-5", contenido={"origen": "Convenio ISL Maule"},
        hash_contenido="h", visto_primera_vez=AHORA, visto_ultima_vez=AHORA, cambiado_en=AHORA,
    ))
    _cita(db_session, ing, date(2031, 3, 10), salutem={"citaHoraInicio": "09:30:00"})
    db_session.commit()
    filas = _filas(as_coordinacion, "Amb Rut")
    assert filas[0]["rut"] == "12345678-5"
    assert (filas[0]["fecha"], filas[0]["hora"]) == ("2031-03-10", "09:30")

    r = as_coordinacion.get(URL + "/excel", params=PERIODO)
    ws = load_workbook(io.BytesIO(r.content)).active
    encabezado = [c.value for c in ws[1]]
    fila = next(row for row in ws.iter_rows(min_row=2, values_only=True) if row[encabezado.index("Nombre")] == "Amb Rut")
    assert fila[encabezado.index("RUT")] == "12345678-5"
    assert str(fila[encabezado.index("Hora")])[:5] == "09:30"


def test_variantes_de_prestaciones_que_no_se_pagan():
    from app.services.reporte_ambulatorio import no_se_paga

    assert no_se_paga("Registro primera acogida")
    assert no_se_paga("Evaluación médica - PAPT")
    assert no_se_paga("EPÍCRISIS ADMINISTRATIVA")
    assert not no_se_paga("Evaluación médica")


def test_lista_blanca_marca_revisar_y_se_cuenta_aparte(as_coordinacion, db_session):
    from app.services.reporte_ambulatorio import glosa_reconocida

    assert glosa_reconocida("Psicología") and glosa_reconocida("MÉDICO/A AT")
    assert glosa_reconocida("Evaluación Psiquiátrica / Psiquiatría")
    assert not glosa_reconocida("Consulta psicológica acompañamiento")

    ing = _caso(db_session, nombre="Amb Revisar")
    _cita(db_session, ing, date(2031, 3, 10), salutem={"prestaciones": [{"codigo": "1", "nombre": "Psicología"}]})
    _cita(db_session, ing, date(2031, 3, 11), salutem={"prestaciones": [
        {"codigo": "2", "nombre": "Consulta psicológica acompañamiento"}]})
    db_session.commit()
    r = as_coordinacion.get(URL, params=PERIODO)
    filas = [i for i in r.json()["items"] if i["nombre"] == "Amb Revisar"]
    assert [(f["fecha"], f["revisar"]) for f in filas] == [("2031-03-10", False), ("2031-03-11", True)]
    assert r.json()["total_revisar"] >= 1


def test_qa014_informe_exige_fechas_de_entrevista_y_envio(as_coordinacion, db_session):
    """Pilar 04-12: el informe sale con fecha de envío, N° y fechas de entrevista y epetista."""
    from app.models.ept import CasoEpt, EntrevistaEpt, PlazoEpt

    for nombre, con_fechas in (("Inf sin fechas", False), ("Inf completo", True)):
        ing = _caso(db_session, nombre=nombre)
        caso = CasoEpt(
            ingreso_id=ing.id, mes="2031-03", fecha_ingreso_ept=date(2031, 2, 20),
            nombre_trabajador=nombre, rut_trabajador="20000000-5", region_trabajador="Maule",
            eista="Ana", factor_riesgo="sobrecarga", informe_realizado=True,
        )
        db_session.add(caso)
        db_session.flush()
        if con_fechas:
            db_session.add(EntrevistaEpt(caso_ept_id=caso.id, fecha=date(2031, 2, 26)))
        db_session.add(PlazoEpt(caso_ept_id=caso.id, fecha_envio=date(2031, 3, 15)))
    db_session.commit()

    def informes(nombre):
        return [f for f in _filas(as_coordinacion, nombre) if f["glosa_prestacion"] == "INFORME DE EPT"]

    assert informes("Inf sin fechas") == []
    [f] = informes("Inf completo")
    assert (f["epetista"], f["num_entrevistas"], f["fechas_entrevista"]) == ("Ana", 1, "26-02-2031")


def test_qa014_faltantes_del_informe():
    from types import SimpleNamespace

    from app.services.reporte_ambulatorio import faltantes_informe

    completo = SimpleNamespace(fechas_entrevista=[date(2031, 2, 26)], eista="Ana")
    assert faltantes_informe(completo, date(2031, 3, 15)) == []
    vacio = SimpleNamespace(fechas_entrevista=[], eista=" ")
    assert faltantes_informe(vacio, None) == ["fecha de envío", "fechas de entrevista", "epetista"]
