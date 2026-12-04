"""reca.tipo_reca con las 14 opciones de «D. Datos de la Resolución» (QA-004, 04-12-2026)

Pilar pidió que el tipo de RECA de Reintegro use la lista de la resolución (1–14). La columna ya
es String(10): solo se traducen los valores guardados. EP → 3 (Enfermedad Profesional),
EC → 7 (Enfermedad Común), AT → 1 (Accidente del Trabajo), AC → 6 (Accidente Común). NPE y
«no_aplica» no tienen equivalente: se conservan tal cual (la app los muestra como «anterior» y
pide elegir una opción al editar). El control médico (estado_reca) no cambia.

El downgrade devuelve 3/7/1/6 a EP/EC/AT/AC; las demás opciones nuevas no tienen vuelta y
quedan como están.

Revision ID: 1650
Revises: 1640
"""
import sqlalchemy as sa
from alembic import op

revision = "1650"
down_revision = "1640"
branch_labels = None
depends_on = None

_MAPA = {"EP": "3", "EC": "7", "AT": "1", "AC": "6"}


def _traducir(mapa: dict[str, str]) -> None:
    reca = sa.table("reca", sa.column("tipo_reca", sa.String))
    for antes, despues in mapa.items():
        op.execute(reca.update().where(reca.c.tipo_reca == antes).values(tipo_reca=despues))


def upgrade() -> None:
    _traducir(_MAPA)


def downgrade() -> None:
    _traducir({v: k for k, v in _MAPA.items()})
