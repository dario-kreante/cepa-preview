"""monto_prestacion: montos de las prestaciones por año (COR-06, 02-12-2026)

CEPA sube la planilla anual de montos (código y/o glosa de la prestación + monto) y el
reporte Ambulatorio muestra el monto según el año de la atención. Sin datos sembrados.

El downgrade borra la tabla.

Revision ID: 1640
Revises: 1630
"""
import sqlalchemy as sa
from alembic import op

revision = "1640"
down_revision = "1630"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "monto_prestacion",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("anio", sa.Integer(), nullable=False),
        sa.Column("fila", sa.Integer(), nullable=False),
        sa.Column("codigo", sa.String(length=40), nullable=True),
        sa.Column("glosa", sa.String(length=200), nullable=True),
        sa.Column("clave_codigo", sa.String(length=40), nullable=True),
        sa.Column("clave_glosa", sa.String(length=200), nullable=True),
        sa.Column("monto_neto", sa.Integer(), nullable=False),
        sa.Column("iva", sa.Integer(), nullable=True),
        sa.Column("monto_total", sa.Integer(), nullable=True),
        sa.Column("cargado_por", sa.String(length=80), nullable=False),
        sa.Column("cargado_en", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_monto_prestacion_anio", "monto_prestacion", ["anio"])


def downgrade() -> None:
    op.drop_index("ix_monto_prestacion_anio", table_name="monto_prestacion")
    op.drop_table("monto_prestacion")
