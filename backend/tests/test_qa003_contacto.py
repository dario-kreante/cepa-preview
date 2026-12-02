"""QA-003 (23-11-2026): la ficha conserva y completa los datos de contacto de SALUTEM."""

from app.domain.comunas import buscar_comuna, codigo_region, region_de_comuna
from app.models.paciente import Paciente
from app.services.salutem_sync.borradores import completar_contacto
from tests.salutem_sync.test_borradores import _persona
from tests.test_ingreso_completar_borrador import _borrador, _payload


def test_region_de_comuna_sin_tildes_ni_mayusculas():
    assert region_de_comuna("TALCA") == "Maule"
    assert region_de_comuna("concepcion") == "Biobío"
    assert region_de_comuna("Comuna inventada") is None
    assert region_de_comuna(None) is None
    assert buscar_comuna("Santiago") == ("13101", "Santiago", "13")
    assert codigo_region("Biobio") == "08"


def test_completar_el_borrador_no_borra_el_contacto_de_salutem(as_admin, db_session):
    p = _borrador(db_session, comuna="Talca", telefono="+56912345678", correo="ana@correo.cl")

    r = as_admin.post("/api/v1/ingresos", json=_payload(paciente_id=p.id))

    assert r.status_code == 201, r.text
    db_session.expire_all()
    p = db_session.get(Paciente, p.id)
    assert (p.comuna, p.telefono, p.correo) == ("Talca", "+56912345678", "ana@correo.cl")


def test_completar_contacto_rellena_solo_lo_vacio(db_session):
    _persona(db_session, 7200, identificacion="12345678-5", comuna="Curicó",
             telefonoMovil="+56911112222", email="nuevo@correo.cl")
    vacio = Paciente(nombre="ANA", rut="123456785", estado_registro="completo")
    con_datos = Paciente(nombre="BEA", rut=None, salutem_persona_id=7200, estado_registro="completo",
                         region="Ñuble", comuna="Chillán", telefono="+56900000000", correo="bea@x.cl")
    db_session.add_all([vacio, con_datos])
    db_session.flush()

    assert completar_contacto(db_session) == 1

    assert (vacio.comuna, vacio.telefono, vacio.correo, vacio.region) == (
        "Curicó", "+56911112222", "nuevo@correo.cl", "Maule")
    assert (con_datos.region, con_datos.comuna, con_datos.telefono, con_datos.correo) == (
        "Ñuble", "Chillán", "+56900000000", "bea@x.cl")
    assert completar_contacto(db_session) == 0


# ── QA 25-11: teléfono y región que no coincidía con la comuna ──────────────


def test_telefono_fijo_si_no_hay_movil(db_session):
    _persona(db_session, 7300, identificacion="11111111-1", comuna="Temuco",
             telefonoMovil="", telefonoFijo="452123456", email="x@correo.cl")
    p = Paciente(nombre="CARLA", rut="111111111", estado_registro="completo")
    db_session.add(p)
    db_session.flush()

    assert completar_contacto(db_session) == 1
    assert (p.telefono, p.comuna, p.region) == ("452123456", "Temuco", "La Araucanía")


def test_completar_contacto_corrige_la_region_que_no_es_de_la_comuna(db_session):
    _persona(db_session, 7400, identificacion="22222222-2", comuna="Concepción")
    p = Paciente(nombre="DANI", rut="222222222", estado_registro="completo",
                 region="Maule", comuna="Concepción", telefono="1", correo="d@x.cl")
    db_session.add(p)
    db_session.flush()

    assert completar_contacto(db_session) == 1
    assert p.region == "Biobío"
    assert completar_contacto(db_session) == 0


def test_alta_del_borrador_deja_la_region_de_su_comuna(as_admin, db_session):
    p = _borrador(db_session, comuna="Concepción", telefono="+56912345678", correo="ana@correo.cl")

    r = as_admin.post("/api/v1/ingresos", json=_payload(paciente_id=p.id, region="Maule"))

    assert r.status_code == 201, r.text
    db_session.expire_all()
    p = db_session.get(Paciente, p.id)
    assert (p.region, p.comuna, p.telefono) == ("Biobío", "Concepción", "+56912345678")


def test_editar_la_comuna_ajusta_la_region(as_admin, db_session):
    p = _borrador(db_session, comuna="Talca", telefono="1", correo="a@x.cl")
    ing = as_admin.post("/api/v1/ingresos", json=_payload(paciente_id=p.id)).json()

    r = as_admin.put(f"/api/v1/ingresos/{ing["id"]}", json={"comuna": "Temuco", "region": "Maule"})

    assert r.status_code == 200, r.text
    db_session.expire_all()
    assert db_session.get(Paciente, p.id).region == "La Araucanía"


def test_comuna_desconocida_conserva_la_region(as_admin, db_session):
    p = _borrador(db_session, comuna="Villa inventada")
    r = as_admin.post("/api/v1/ingresos", json=_payload(paciente_id=p.id, region="Maule"))
    assert r.status_code == 201, r.text
    db_session.expire_all()
    assert db_session.get(Paciente, p.id).region == "Maule"


def test_completar_contacto_audita_y_trata_vacio_como_nulo(db_session):
    from sqlalchemy import select

    from app.models.audit_log import AuditLog

    _persona(db_session, 7500, identificacion="33333333-3", comuna="Talca", telefonoMovil="+56933333333")
    p = Paciente(nombre="ELSA", rut="333333333", estado_registro="completo",
                 region="Biobío", comuna="Talca", telefono="", correo="e@x.cl")
    db_session.add(p)
    db_session.flush()

    assert completar_contacto(db_session) == 1
    assert (p.telefono, p.region) == ("+56933333333", "Maule")
    [traza] = db_session.scalars(
        select(AuditLog).where(AuditLog.entity == "paciente", AuditLog.entity_id == str(p.id))
    ).all()
    assert "region=Biobío" in traza.valor_anterior and "region=Maule" in traza.valor_nuevo
