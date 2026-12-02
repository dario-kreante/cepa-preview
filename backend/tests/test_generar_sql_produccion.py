"""El generador de .sql del paso a producción entrega scripts ejecutables en Oracle."""

import importlib.util
import re
from pathlib import Path

import pytest

RUTA = Path(__file__).resolve().parents[2] / "ops" / "produccion" / "generar_sql.py"


@pytest.fixture(scope="module")
def salida(tmp_path_factory):
    spec = importlib.util.spec_from_file_location("generar_sql", RUTA)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    destino = tmp_path_factory.mktemp("sql")
    resumen = modulo.generar("UTCEPA01", "oracle", destino)
    return (
        resumen,
        (destino / "01_estructura.sql").read_text(encoding="utf-8"),
        (destino / "02_datos_base.sql").read_text(encoding="utf-8"),
    )


def test_todos_los_objetos_van_con_esquema(salida):
    _, estructura, datos = salida
    for texto in (estructura, datos):
        for m in re.finditer(r"\b(?:CREATE TABLE|ALTER TABLE|INSERT INTO|REFERENCES)\s+(\S+)", texto):
            assert m.group(1).startswith("UTCEPA01."), m.group(0)
        for m in re.finditer(r"\bCREATE (?:UNIQUE )?INDEX\s+(\S+)\s+ON\s+(\S+)", texto):
            assert m.group(1).startswith("UTCEPA01.") and m.group(2).startswith("UTCEPA01.")


def test_sin_construcciones_que_oracle_rechaza_en_un_script(salida):
    _, estructura, datos = salida
    assert "RETURNING" not in estructura + datos
    assert not re.search(r"\d{2}:\d{2}[+-]\d{2}:\d{2}'", estructura + datos)
    assert "END;" in estructura  # el bloque PL/SQL del trigger conserva su ";"


def test_version_final_y_commit(salida):
    resumen, _, datos = salida
    assert datos.count("alembic_version") == 1
    assert f"INSERT INTO UTCEPA01.alembic_version (version_num) VALUES ('{resumen['head']}')" in datos
    assert datos.rstrip().endswith("COMMIT\n/")
