"""Tests del modelo AlertaNotif (CEPA-100, CEPA-101).

Desviación 1: el modelo usa AlertaNotif/alerta_notif en lugar de Alerta/alerta
para coexistir con app.models.farmacos.Alerta (EPIC-02).
"""

from sqlalchemy import BigInteger, DateTime, String

from app.domain.enums_alertas import EstadoAlerta, TipoAlerta
from app.models.alertas import AlertaNotif


def test_tabla_alerta_notif_nombre_y_columnas():
    tabla = AlertaNotif.__table__
    assert tabla.name == "alerta_notif"
    columnas = set(tabla.columns.keys())
    assert columnas == {
        "id",
        "tipo",
        "estado",
        "caso_id",
        "caso_tipo",
        "usuario_id",
        "plazo_objetivo",
        "ventana_dias",
        "generada_en",
        "resuelta_en",
        "email_enviado",
    }


def test_reglas_portabilidad_alerta_notif():
    tabla = AlertaNotif.__table__
    nombres = [tabla.name, *tabla.columns.keys()]
    for nombre in nombres:
        assert nombre == nombre.lower(), f"{nombre} debe ir en minúscula"
        assert len(nombre) <= 30, f"{nombre} supera 30 chars"


def test_pk_identity_y_tipos_genericos_alerta_notif():
    cols = AlertaNotif.__table__.columns
    assert cols["id"].primary_key
    assert cols["id"].identity is not None
    assert isinstance(cols["id"].type, BigInteger)
    assert isinstance(cols["tipo"].type, String)
    assert isinstance(cols["estado"].type, String)
    assert isinstance(cols["generada_en"].type, DateTime)
    assert cols["generada_en"].type.timezone is True


def test_enum_tipo_alerta_contiene_todos_los_tipos_rn1():
    tipos = {t.value for t in TipoAlerta}
    assert "control_medico" in tipos
    assert "vencimiento_licencia" in tipos
    assert "plazo_ept" in tipos
    assert "plazo_isl" in tipos
    assert "consentimiento_pendiente" in tipos
    assert "receta_por_renovar" in tipos
    assert "oda_por_vencer" in tipos
    assert "gaf_licencia" in tipos  # CEPA-075 / COMP-2609-20
    assert "licencia_en_control" in tipos
    assert "receta_en_control" in tipos
    assert "inasistencia" in tipos  # Fase 2 (cita desde SALUTEM)
    assert "posible_encuadre" in tipos  # reunión 29-10 (D6)
    assert "cita_fuera_de_oda" in tipos  # reunión 29-10 (D9)
    assert "plazo_insumos_ept" in tipos  # reunión 29-10 (D10)
    assert "reca_por_solicitar" in tipos  # QA-003
    assert "proyeccion_reintegro" in tipos  # QA-003
    assert "pendiente_remitir_isl" in tipos  # QA-010
    assert "licencia_sin_reintegro" in tipos  # QA-010a (QA 25-11)
    assert len(tipos) == 19


def test_enum_estado_alerta():
    assert {e.value for e in EstadoAlerta} == {"pendiente", "leida", "resuelta"}
