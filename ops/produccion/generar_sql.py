"""Genera los .sql del paso a producción a partir de las migraciones de Alembic.

Infraestructura y el DBA de DTI crean el esquema PROD vacío con scripts SQL, sin
ejecutar la aplicación. Este generador corre ``alembic upgrade head --sql`` (modo
offline: no se conecta a ninguna base) y reescribe la salida para que el DBA la
pueda ejecutar como SYSTEM en SQL*Plus o SQL Developer:

- ``01_estructura.sql``: tablas, índices, restricciones y el trigger, en el orden
  de las migraciones.
- ``02_datos_base.sql``: los catálogos que traen las migraciones (festivos,
  tramos GAF, configuración de alertas, fármacos, lease de SALUTEM) y la versión
  de Alembic.

Ajustes sobre la salida de Alembic:

- Todo objeto se nombra como ``ESQUEMA.OBJETO`` (pedido de DTI).
- Las sentencias de ``alembic_version`` se reemplazan por un único INSERT con la
  versión final; el ``RETURNING ... INTO :ret_0`` que genera Alembic no corre en
  un script.
- Los literales de fecha con ``+00:00`` se dejan sin zona: Oracle no los acepta
  con las máscaras ``YYYY-MM-DD HH24:MI:SS[.FF]`` que genera SQLAlchemy.

Uso, desde ``backend/``::

    uv run python ../ops/produccion/generar_sql.py --esquema UTCEPA01

El parámetro ``--dialecto postgresql`` existe solo para validar el generador
contra una base PostgreSQL local; lo que se entrega a DTI es la salida Oracle.
"""

from __future__ import annotations

import argparse
import io
import re
from datetime import date
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

BACKEND = Path(__file__).resolve().parents[2] / "backend"
SALIDA = Path(__file__).resolve().parent / "sql"

URLS = {
    "oracle": "oracle+oracledb://usuario:clave@host:1521/?sid=SID",
    "postgresql": "postgresql+psycopg://usuario:clave@host:5432/db",
}

IDENT = r"[A-Za-z_][A-Za-z0-9_$#]*"
DDL = ("CREATE", "ALTER", "DROP", "COMMENT")
DATOS = ("INSERT", "UPDATE", "DELETE")


def sql_offline(dialecto: str) -> tuple[str, str]:
    """Devuelve (sql, revisión head) de ``alembic upgrade head --sql``."""
    buffer = io.StringIO()
    cfg = Config(str(BACKEND / "alembic.ini"), output_buffer=buffer)
    cfg.set_main_option("script_location", str(BACKEND / "migrations"))
    cfg.set_main_option("sqlalchemy.url", URLS[dialecto])
    command.upgrade(cfg, "head", sql=True)
    head = ScriptDirectory.from_config(cfg).get_current_head()
    return buffer.getvalue(), head


def separar(sql: str, dialecto: str) -> list[str]:
    """Parte la salida de Alembic en sentencias, sin comentarios ni vacías."""
    if dialecto == "oracle":
        trozos = re.split(r"\n/\n", sql)
    else:
        trozos = re.split(r";\n\n", sql)
    sentencias = []
    for trozo in trozos:
        lineas = [l for l in trozo.splitlines() if not l.lstrip().startswith("--")]
        cuerpo = "\n".join(lineas).strip()
        if dialecto != "oracle":
            # En Oracle el ";" final es parte del bloque PL/SQL (``END;``).
            cuerpo = cuerpo.rstrip(";").strip()
        if cuerpo:
            sentencias.append(cuerpo)
    return sentencias


def tablas_creadas(sentencias: list[str]) -> set[str]:
    return {
        m.group(1)
        for s in sentencias
        if (m := re.match(rf"CREATE TABLE ({IDENT})", s))
    }


def calificar(sentencia: str, esquema: str, tablas: set[str], dialecto: str) -> str:
    """Antepone el esquema a tablas, índices y triggers de la sentencia."""

    def tabla(m: re.Match) -> str:
        nombre = m.group(2)
        if nombre not in tablas:
            return m.group(0)
        return f"{m.group(1)}{esquema}.{nombre}"

    # Nombre de tabla tras estas palabras; se ignora si va seguido de "." porque
    # entonces es un calificador de columna (``licencia_medica.eeag_gaf``).
    s = re.sub(
        rf"(\b(?:TABLE|INTO|UPDATE|FROM|JOIN|REFERENCES|ON)\s+)({IDENT})\b(?!\.)",
        tabla,
        sentencia,
        flags=re.IGNORECASE,
    )
    if dialecto == "oracle":
        # En PostgreSQL índices y triggers viven en el esquema de su tabla y no
        # se califican.
        s = re.sub(rf"(\bINDEX\s+)({IDENT})(\s+ON\b)", rf"\1{esquema}.\2\3", s)
        s = re.sub(rf"(\bDROP\s+INDEX\s+)({IDENT})\b(?!\.)", rf"\1{esquema}.\2", s)
        s = re.sub(rf"(\bTRIGGER\s+)({IDENT})(\s)", rf"\1{esquema}.\2\3", s)
    return s


def sin_zona(sentencia: str) -> str:
    def quitar(m: re.Match) -> str:
        if m.group(2) not in ("+00:00", "-00:00"):
            raise ValueError(f"Literal con zona distinta de UTC: {m.group(0)}")
        return f"'{m.group(1)}'"

    return re.sub(r"'(\d{4}-\d{2}-\d{2} [0-9:.]+)([+-]\d{2}:\d{2})'", quitar, sentencia)


def cabecera(titulo: str, esquema: str, head: str, dialecto: str) -> str:
    lineas = [
        f"-- SIGE-CEPA — {titulo}",
        f"-- Esquema: {esquema} · versión de la base: {head} · generado el {date.today():%d-%m-%Y}",
        "-- Generado con ops/produccion/generar_sql.py a partir de las migraciones de Alembic.",
        "-- No editar a mano: si cambia una migración, se vuelve a generar.",
        "",
    ]
    if dialecto == "oracle":
        lineas += [
            "SET DEFINE OFF",
            "SET SQLBLANKLINES ON",
            "WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK",
            "",
        ]
    return "\n".join(lineas)


def unir(sentencias: list[str], dialecto: str) -> str:
    fin = "\n/\n\n" if dialecto == "oracle" else ";\n\n"
    return "".join(s + fin for s in sentencias)


def generar(esquema: str, dialecto: str, destino: Path) -> dict[str, int]:
    sql, head = sql_offline(dialecto)
    sentencias = separar(sql, dialecto)
    tablas = tablas_creadas(sentencias)

    estructura: list[str] = []
    datos: list[str] = []
    for s in sentencias:
        if s.upper() in ("BEGIN", "COMMIT"):
            continue  # control de transacción de la salida PostgreSQL
        if "alembic_version" in s and not s.startswith("CREATE TABLE"):
            continue  # se reemplaza por un único INSERT al final
        s = calificar(s, esquema, tablas, dialecto)
        if dialecto == "oracle":
            s = sin_zona(s)
        primera = s.split(None, 1)[0].upper()
        if primera in DDL:
            estructura.append(s)
        elif primera in DATOS:
            datos.append(s)
        else:
            raise ValueError(f"Sentencia no clasificada:\n{s}")

    datos.append(f"INSERT INTO {esquema}.alembic_version (version_num) VALUES ('{head}')")
    datos.append("COMMIT")

    destino.mkdir(parents=True, exist_ok=True)
    (destino / "01_estructura.sql").write_text(
        cabecera("estructura del esquema", esquema, head, dialecto) + "\n" + unir(estructura, dialecto),
        encoding="utf-8",
    )
    (destino / "02_datos_base.sql").write_text(
        cabecera("datos base", esquema, head, dialecto) + "\n" + unir(datos, dialecto),
        encoding="utf-8",
    )
    return {
        "tablas": len(tablas),
        "estructura": len(estructura),
        "datos": len(datos),
        "head": head,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--esquema", default="UTCEPA01")
    parser.add_argument("--dialecto", choices=sorted(URLS), default="oracle")
    parser.add_argument("--destino", type=Path, default=SALIDA)
    args = parser.parse_args()
    resumen = generar(args.esquema, args.dialecto, args.destino)
    print(
        f"Versión {resumen['head']}: {resumen['tablas']} tablas, "
        f"{resumen['estructura']} sentencias de estructura y {resumen['datos']} de datos "
        f"en {args.destino}"
    )


if __name__ == "__main__":
    main()
