"""WA-01 (01-12-2026): biblioteca clínica del paciente desde SALUTEM, por carpeta."""
import pytest

from app.config import get_settings
from app.integrations.salutem.models import ArchivoSalutem
from tests.salutem_falso import SalutemFalso
from tests.test_documentos_salutem_paciente_api import PERSONA, _paciente

URL = "/api/v1/pacientes/{}/biblioteca-clinica"


@pytest.fixture
def salutem(monkeypatch):
    falso = SalutemFalso()
    falso.agregar_archivo(10, PERSONA, "evaluacion.pdf", "20-11-2026 10:00", directorio_id=3,
                          directorio_nombre="Biblioteca Clínica")
    falso.agregar_archivo(11, PERSONA, "informe.pdf", "21-11-2026 10:00", directorio_id=3,
                          directorio_nombre="Biblioteca Clínica")
    falso.agregar_archivo(12, PERSONA, "licencia.pdf", "21-11-2026 11:00", directorio_id=1,
                          directorio_nombre="Licencias")
    falso.agregar_archivo(13, PERSONA, "suelto.pdf", "22-11-2026 11:00")
    falso.agregar_archivo(99, 555, "de otra persona.pdf", directorio_id=3, directorio_nombre="Biblioteca Clínica")
    monkeypatch.setattr("app.routers.documentos_salutem.get_salutem_client", lambda: falso)
    return falso


def test_lee_la_carpeta_del_listado():
    a = ArchivoSalutem.desde_api({"id": 1, "nombre": "x", "directorioId": "7", "directorioNombre": " Clínica "}, 1)
    assert (a.directorio_id, a.directorio_nombre) == (7, "Clínica")
    a = ArchivoSalutem.desde_api({"id": 1, "nombre": "x", "directorioId": "nada"}, 1)
    assert a.directorio_id is None


def test_agrupa_por_carpeta_y_marca_la_biblioteca_clinica(as_admin, db_session, salutem):
    paciente, _ = _paciente(db_session)
    db_session.commit()
    r = as_admin.get(URL.format(paciente.id))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["directorio_configurado"] is None and body["error"] is None
    resumen = [(c["directorio_nombre"], c["es_biblioteca"], [a["archivo_id"] for a in c["archivos"]])
               for c in body["carpetas"]]
    assert resumen == [
        ("Biblioteca Clínica", True, [11, 10]),  # primero la biblioteca, lo más nuevo arriba
        ("Licencias", False, [12]),
        ("Sin carpeta", False, [13]),
    ]


def test_con_directorio_configurado_pide_solo_esa_carpeta(as_admin, db_session, salutem, monkeypatch):
    monkeypatch.setattr(get_settings(), "salutem_directorio_biblioteca_id", 3)
    paciente, _ = _paciente(db_session)
    db_session.commit()
    body = as_admin.get(URL.format(paciente.id)).json()
    assert body["directorio_configurado"] == 3
    assert [(c["directorio_id"], c["es_biblioteca"], len(c["archivos"])) for c in body["carpetas"]] == [(3, True, 2)]


def test_abre_un_archivo_del_paciente_y_no_uno_ajeno(as_admin, db_session, salutem):
    paciente, _ = _paciente(db_session)
    db_session.commit()
    r = as_admin.get(URL.format(paciente.id) + "/10/contenido")
    assert r.status_code == 200
    assert r.content.startswith(b"%PDF")
    assert as_admin.get(URL.format(paciente.id) + "/99/contenido").status_code == 404


def test_salutem_caido_avisa_sin_romper(as_admin, db_session, salutem):
    paciente, _ = _paciente(db_session)
    salutem.personas_archivos_caidas.add(PERSONA)
    db_session.commit()
    body = as_admin.get(URL.format(paciente.id)).json()
    assert body["carpetas"] == [] and "SALUTEM" in body["error"]
