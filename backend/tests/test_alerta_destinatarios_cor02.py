"""COR-02 (01-12-2026): destinatarios de correo por tipo de alerta. Datos ficticios."""
import io
from datetime import datetime, timezone

from openpyxl import Workbook
from sqlalchemy import select

from app.models.alertas import AlertaNotif
from app.models.config_alerta import AlertaDestinatario
from app.services.alerta_destinatarios import tipos_de_texto
from app.services.alertas import enviar_correos_alertas
from app.services.email_sender import FakeEmailSender

URL = "/api/v1/config-alertas/destinatarios"


def test_traduce_la_columna_tipo_alerta():
    tipos, sin = tipos_de_texto("Licencias, recetas, próximo control, reintegro, inasistencias, anulaciones")
    assert {"vencimiento_licencia", "receta_por_renovar", "control_medico", "proyeccion_reintegro",
            "licencia_sin_reintegro", "inasistencia"} <= tipos
    assert sin == ["anulaciones"]
    tipos, sin = tipos_de_texto("Ingresos, pendientes de folio, EPT y RECA")
    assert {"paciente_pendiente_folio", "plazo_ept", "reca_por_solicitar"} <= tipos
    assert "ingresos" in sin
    assert tipos_de_texto("Sin alerta") == (set(), ["sin alerta"])


def _planilla() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.append(["Nombre", "RUT", "Cargo", "Programa", "Tipo alerta", "Correo genérico", "Correo utalca"])
    ws.append(["Persona Uno", "1-9", "Gestora", "Todos los programas ISL", "ODAS, inasistencias",
               "generico.uno@ejemplo.cl ", "uno@ejemplo.cl"])
    ws.append(["Persona Dos", "2-7", "Coordinación", "Todos", "Sin alerta", "", "dos@ejemplo.cl"])
    ws.append(["Persona Tres", "3-5", "TENS", "PAPT", "Licencias", "", "correo-malo"])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_importa_la_planilla_y_es_idempotente(as_coordinacion, db_session):
    r = as_coordinacion.post(f"{URL}/importar", files={"file": ("equipo.xlsx", _planilla())})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["creados"] == 4  # oda_por_vencer, cita_fuera_de_oda, inasistencia, posible_encuadre
    assert len(body["errores"]) == 1 and "Persona Tres" in body["errores"][0]
    filas = db_session.scalars(select(AlertaDestinatario)).all()
    assert {f.correo for f in filas} == {"generico.uno@ejemplo.cl"}  # el genérico sirve en reemplazos
    assert {f.ambito for f in filas} == {"Todos los programas ISL"}
    r = as_coordinacion.post(f"{URL}/importar", files={"file": ("equipo.xlsx", _planilla())})
    assert (r.json()["creados"], r.json()["actualizados"]) == (0, 4)


def test_coordinacion_cambia_el_destinatario_por_un_reemplazo(as_coordinacion):
    r = as_coordinacion.post(URL, json={"tipo": "vencimiento_licencia", "nombre": "Titular", "correo": "titular@ejemplo.cl"})
    assert r.status_code == 201, r.text
    did = r.json()["id"]
    assert as_coordinacion.post(URL, json={"tipo": "vencimiento_licencia", "nombre": "Otra",
                                           "correo": "TITULAR@ejemplo.cl"}).status_code == 409
    r = as_coordinacion.put(f"{URL}/{did}", json={"tipo": "vencimiento_licencia", "nombre": "Reemplazo",
                                                  "correo": "reemplazo@ejemplo.cl", "activo": True})
    assert r.status_code == 200 and r.json()["correo"] == "reemplazo@ejemplo.cl"
    assert [d["nombre"] for d in as_coordinacion.get(URL).json()] == ["Reemplazo"]
    assert as_coordinacion.delete(f"{URL}/{did}").status_code == 204


def test_solo_coordinacion_escribe(as_admin):
    assert as_admin.get(URL).status_code == 200
    assert as_admin.post(URL, json={"tipo": "inasistencia", "nombre": "X", "correo": "x@ejemplo.cl"}).status_code == 403


def test_el_correo_de_la_alerta_va_a_los_destinatarios_activos_de_su_tipo(db_session):
    db_session.add_all([
        AlertaDestinatario(tipo="inasistencia", nombre="A", correo="a@ejemplo.cl", activo=True),
        AlertaDestinatario(tipo="inasistencia", nombre="B", correo="b@ejemplo.cl", activo=False),
        AlertaDestinatario(tipo="oda_por_vencer", nombre="C", correo="c@ejemplo.cl", activo=True),
    ])
    alerta = AlertaNotif(tipo="inasistencia", estado="pendiente", caso_id=1, caso_tipo="salutem_cita",
                         plazo_objetivo=datetime(2026, 12, 1, tzinfo=timezone.utc), ventana_dias=0,
                         email_enviado=False)
    sin_destino = AlertaNotif(tipo="plazo_ept", estado="pendiente", caso_id=2, caso_tipo="ept",
                              plazo_objetivo=datetime(2026, 12, 1, tzinfo=timezone.utc), ventana_dias=0,
                              email_enviado=False)
    db_session.add_all([alerta, sin_destino])
    db_session.flush()
    sender = FakeEmailSender()
    r = enviar_correos_alertas(db_session, sender=sender)
    assert [m["to"] for m in sender.enviados] == ["a@ejemplo.cl"]
    assert r == {"enviados": 1, "omitidas": 1}
    assert alerta.email_enviado is True and sin_destino.email_enviado is False
