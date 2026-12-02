"""API de pacientes borrador: lista de pendientes de folio, descarte y buscador."""

from datetime import date, datetime, timezone

from sqlalchemy import select

from app.models.alertas import AlertaNotif
from app.models.audit_log import AuditLog
from app.models.paciente import Paciente
from app.models.salutem_copia import SalutemAtencion, SalutemPersona

_T = datetime(2026, 9, 16, 15, 0, tzinfo=timezone.utc)


def _persona(db, salutem_id, identificacion, rut=None):
    db.add(SalutemPersona(salutem_id=salutem_id, rut=rut, contenido={"identificacion": identificacion},
                          hash_contenido="h", visto_primera_vez=_T, visto_ultima_vez=_T, cambiado_en=_T))


def _atencion(db, cita_id, persona_id, fecha, especialidad):
    db.add(SalutemAtencion(cita_id=cita_id, persona_id=persona_id, fecha_cita=fecha,
                           contenido={"especialidadNombre": especialidad}, hash_contenido="h",
                           visto_primera_vez=_T, visto_ultima_vez=_T, cambiado_en=_T))


def _borrador(db, nombre="Ana Borrador", persona_id=None, estado="pendiente_folio", rut=None):
    p = Paciente(nombre=nombre, rut=rut, estado_registro=estado, origen="SALUTEM",
                 salutem_persona_id=persona_id)
    db.add(p)
    db.flush()
    return p


def _alerta(db, paciente_id):
    a = AlertaNotif(tipo="paciente_pendiente_folio", estado="pendiente", caso_id=paciente_id,
                    caso_tipo="paciente", usuario_id=None, plazo_objetivo=_T, ventana_dias=0,
                    email_enviado=False)
    db.add(a)
    db.flush()
    return a


def test_lista_resume_las_atenciones_del_borrador(as_admin, db_session):
    _persona(db_session, 9001, "sin_id_1141409")
    p = _borrador(db_session, persona_id=9001)
    _atencion(db_session, 1, 9001, date(2026, 9, 10), "Médico/a")
    _atencion(db_session, 2, 9001, date(2026, 9, 14), "Psicólogo/a")
    _atencion(db_session, 3, 9001, date(2026, 9, 15), "Médico/a")

    r = as_admin.get("/api/v1/pacientes/pendientes-folio")

    assert r.status_code == 200
    [fila] = r.json()
    assert fila["id"] == p.id
    assert fila["nombre"] == "Ana Borrador"
    assert fila["rut"] is None
    assert fila["identificacion_salutem"] == "sin_id_1141409"
    assert fila["salutem_persona_id"] == 9001
    assert fila["primera_atencion"] == "2026-09-10"
    assert fila["ultima_atencion"] == "2026-09-15"
    assert fila["atenciones"] == 3
    assert sorted(fila["especialidades"]) == ["Médico/a", "Psicólogo/a"]
    assert "creado_en" in fila


def test_lista_excluye_completos_y_descartados(as_admin, db_session):
    _borrador(db_session, "Pendiente")
    _borrador(db_session, "Descartado", estado="descartado")
    _borrador(db_session, "Completo", estado="completo")

    r = as_admin.get("/api/v1/pacientes/pendientes-folio")

    assert [f["nombre"] for f in r.json()] == ["Pendiente"]
    assert r.json()[0]["atenciones"] == 0
    assert r.json()[0]["primera_atencion"] is None


def test_lista_tambien_auditor(as_auditor, as_admin, as_coordinacion):
    # CA-012 (QA 25-11): perfiles acumulativos; antes este rol recibía 403.
    assert as_auditor.get("/api/v1/pacientes/pendientes-folio").status_code in (200, 201, 204)
    assert as_admin.get("/api/v1/pacientes/pendientes-folio").status_code == 200
    assert as_coordinacion.get("/api/v1/pacientes/pendientes-folio").status_code == 200


def test_descartar_sin_motivo_es_422(as_admin, db_session):
    p = _borrador(db_session)
    assert as_admin.post(f"/api/v1/pacientes/{p.id}/descartar", json={}).status_code == 422
    assert as_admin.post(f"/api/v1/pacientes/{p.id}/descartar", json={"motivo": ""}).status_code == 422


def test_descartar_registra_motivo_actor_alerta_y_auditoria(as_admin, db_session):
    p = _borrador(db_session)
    alerta = _alerta(db_session, p.id)

    r = as_admin.post(f"/api/v1/pacientes/{p.id}/descartar", json={"motivo": "Paciente de prueba"})

    assert r.status_code == 200
    assert r.json()["estado_registro"] == "descartado"
    db_session.refresh(p)
    db_session.refresh(alerta)
    assert (p.motivo_descarte, p.descartado_por) == ("Paciente de prueba", "admin_test")
    assert p.descartado_en is not None
    assert alerta.estado == "resuelta"
    acciones = db_session.scalars(
        select(AuditLog).where(AuditLog.entity == "paciente", AuditLog.entity_id == str(p.id))
    ).all()
    assert [(a.actor, a.action) for a in acciones] == [("admin_test", "UPDATE")]
    assert acciones[0].valor_anterior == "pendiente_folio"
    assert acciones[0].valor_nuevo == "descartado: Paciente de prueba"


def test_descartar_un_completo_es_409(as_admin, db_session):
    p = _borrador(db_session, estado="completo")
    r = as_admin.post(f"/api/v1/pacientes/{p.id}/descartar", json={"motivo": "x"})
    assert r.status_code == 409


def test_descartar_inexistente_es_404(as_admin):
    assert as_admin.post("/api/v1/pacientes/999999/descartar", json={"motivo": "x"}).status_code == 404


def test_descartar_auditor_permitido(as_auditor, db_session):
    # CA-012 (QA 25-11): perfiles acumulativos; antes este rol recibía 403.
    p = _borrador(db_session)
    assert as_auditor.post(f"/api/v1/pacientes/{p.id}/descartar", json={"motivo": "x"}).status_code in (200, 201, 204)


def test_buscador_incluye_borrador_y_excluye_descartado(as_auditor, db_session):
    _borrador(db_session, "Zoe Buscable")
    _borrador(db_session, "Zoe Descartada", estado="descartado")

    r = as_auditor.get("/api/v1/pacientes/buscar", params={"q": "Zoe"})

    assert r.status_code == 200
    assert [(x["nombre"], x["estado_registro"]) for x in r.json()] == [("Zoe Buscable", "pendiente_folio")]


def test_lista_no_usa_listas_in_literales(as_admin, db_session):
    """Oracle admite máximo 1000 elementos en un IN (ORA-01795): debe ser subconsulta/join."""
    import re

    from sqlalchemy import event

    for i in range(3):
        _persona(db_session, 9100 + i, f"id{i}")
        _borrador(db_session, nombre=f"B{i}", persona_id=9100 + i)
        _atencion(db_session, 900 + i, 9100 + i, date(2026, 9, 10), "Médico/a")

    sentencias: list[str] = []

    def capturar(conn, cursor, statement, parameters, context, executemany):
        sentencias.append(statement)

    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", capturar)
    try:
        r = as_admin.get("/api/v1/pacientes/pendientes-folio")
    finally:
        event.remove(engine, "before_cursor_execute", capturar)

    assert r.status_code == 200 and len(r.json()) == 3
    assert sentencias
    for s in sentencias:
        assert not re.search(r"\bIN\s*\(\s*(%\(|\$\d|\?|:)", s, re.IGNORECASE), s


# --- Citas de SALUTEM en la ficha del borrador (QA 06-11: cita recepcionada de un borrador sin ingreso) ---

def _cita(db, cita_id, persona_id, fecha, *, estado_id=1, desaparecida=False, **contenido):
    from app.models.salutem_copia import SalutemCita

    db.add(SalutemCita(cita_id=cita_id, persona_id=persona_id, fecha_cita=fecha, estado_id=estado_id,
                       contenido=contenido, hash_contenido="h", visto_primera_vez=_T,
                       visto_ultima_vez=_T, cambiado_en=_T,
                       desaparecida_en=_T if desaparecida else None))
    db.flush()


def test_vista_360_del_borrador_trae_sus_citas_de_salutem(as_auditor, db_session):
    _persona(db_session, 9101, "sin_id_2817285")
    p = _borrador(db_session, nombre="Paciente Prueba", persona_id=9101)
    _cita(db_session, 16626042, 9101, date(2026, 11, 4), estado_id=8,
          citaHoraInicio="10:30", estadoCitaNombre="Recepcionado",
          especialidadNombre="Contención Psicologíca", profesionalNombre="PROFESIONAL PRUEBA")
    _cita(db_session, 16626050, 9101, date(2026, 11, 20), citaHoraInicio="09:00",
          estadoCitaNombre="Agendado", especialidadNombre="Médico/a", profesionalNombre="OTRO")
    _cita(db_session, 16626060, 9101, date(2026, 11, 5), desaparecida=True)
    _cita(db_session, 16626070, 9999, date(2026, 11, 6))  # de otra persona

    r = as_auditor.get(f"/api/v1/pacientes/{p.id}/vista-360")

    assert r.status_code == 200
    citas = r.json()["citas_salutem"]
    assert [c["cita_id"] for c in citas] == [16626050, 16626042]
    assert citas[1] == {
        "cita_id": 16626042,
        "fecha": "2026-11-04",
        "hora": "10:30",
        "estado": "Recepcionado",
        "especialidad": "Contención Psicologíca",
        "profesional": "PROFESIONAL PRUEBA",
    }


def test_vista_360_sin_persona_salutem_no_trae_citas(as_auditor, db_session):
    p = _borrador(db_session, persona_id=None)

    r = as_auditor.get(f"/api/v1/pacientes/{p.id}/vista-360")

    assert r.status_code == 200
    assert r.json()["citas_salutem"] == []


def test_vista_360_con_ingreso_no_repite_las_citas_de_salutem(as_admin, db_session):
    """Con ingreso, las citas ya se importan al ingreso: la lista del borrador queda vacía."""
    from app.models.ingreso import Ingreso

    _persona(db_session, 9102, "sin_id_1")
    p = _borrador(db_session, persona_id=9102, estado="completo", rut="111111111")
    db_session.add(Ingreso(paciente_id=p.id, folio="F-2026-9102", fecha_ingreso=date(2026, 11, 1),
                           tipo_derivacion="DIAT", tipo_ingreso="convenio", estado="activo"))
    _cita(db_session, 16626080, 9102, date(2026, 11, 4))

    r = as_admin.get(f"/api/v1/pacientes/{p.id}/vista-360")

    assert r.status_code == 200
    assert r.json()["citas_salutem"] == []
