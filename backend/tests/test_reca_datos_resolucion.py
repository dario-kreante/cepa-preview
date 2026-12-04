"""QA-004 (Pilar, 04-12-2026): el tipo de RECA de Reintegro usa las 14 opciones de
«D. Datos de la Resolución»; los valores anteriores se traducen (migración 1650) o se conservan."""

import importlib.util
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import select

from app.domain.reintegro_enums import RESOLUCION_RECA_TEXTO, TipoResolucionReca, texto_reca
from app.models.reintegro import Reca
from tests.test_reca_api import _crear_caso, _payload_reca


def test_catalogo_de_14_opciones():
    assert [t.value for t in TipoResolucionReca] == [str(n) for n in range(1, 15)]
    assert RESOLUCION_RECA_TEXTO["3"] == "Enfermedad Profesional"
    assert RESOLUCION_RECA_TEXTO["14"] == "Incidente laboral sin lesión"
    assert texto_reca("8") == "8 Siniestro de trabajador no protegido por la Ley 16.744"
    assert texto_reca("NPE") == "NPE (anterior)"
    assert texto_reca("no_aplica") == "No aplica (anterior)"
    assert texto_reca(None) is None


def test_api_acepta_las_opciones_nuevas_y_rechaza_las_anteriores(as_admin):
    caso_id = _crear_caso(as_admin)
    malo = as_admin.post(f"/api/v1/reintegros/{caso_id}/reca", json=_payload_reca(tipo_reca="AT"))
    assert malo.status_code == 422
    r = as_admin.post(f"/api/v1/reintegros/{caso_id}/reca", json=_payload_reca(tipo_reca="13"))
    assert r.status_code == 201, r.text
    assert r.json()["tipo_reca"] == "13"
    assert r.json()["tipo_reca_texto"] == "13 Derivación a otro organismo administrador"
    p = as_admin.patch(f"/api/v1/reintegros/{caso_id}/reca", json={"tipo_reca": "5"})
    assert p.status_code == 200, p.text
    assert p.json()["tipo_reca_texto"].startswith("5 Enfermedad laboral")


def test_valor_anterior_se_lee_sin_error(as_admin, db_session):
    caso_id = _crear_caso(as_admin)
    as_admin.post(f"/api/v1/reintegros/{caso_id}/reca", json=_payload_reca())
    reca = db_session.scalar(select(Reca).where(Reca.caso_reintegro_id == caso_id))
    reca.tipo_reca = "NPE"
    db_session.commit()
    r = as_admin.get(f"/api/v1/reintegros/{caso_id}/reca")
    assert r.status_code == 200, r.text
    assert (r.json()["tipo_reca"], r.json()["tipo_reca_texto"]) == ("NPE", "NPE (anterior)")


def _migracion_1650():
    ruta = Path(__file__).resolve().parents[1] / "migrations" / "versions" / "1650_reca_datos_resolucion.py"
    spec = importlib.util.spec_from_file_location("mig_1650", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_migracion_traduce_los_valores_anteriores(as_admin, db_session):
    ids = []
    for tipo in ("EP", "EC", "AT", "AC", "NPE", "no_aplica"):
        caso_id = _crear_caso(as_admin)
        as_admin.post(f"/api/v1/reintegros/{caso_id}/reca", json=_payload_reca())
        reca = db_session.scalar(select(Reca).where(Reca.caso_reintegro_id == caso_id))
        reca.tipo_reca = tipo
        ids.append(reca.id)
    db_session.commit()
    mig = _migracion_1650()
    with Operations.context(MigrationContext.configure(db_session.connection())):
        mig.upgrade()
    db_session.expire_all()
    assert [db_session.get(Reca, i).tipo_reca for i in ids] == ["3", "7", "1", "6", "NPE", "no_aplica"]
    with Operations.context(MigrationContext.configure(db_session.connection())):
        mig.downgrade()
    db_session.expire_all()
    assert [db_session.get(Reca, i).tipo_reca for i in ids] == ["EP", "EC", "AT", "AC", "NPE", "no_aplica"]
