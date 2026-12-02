"""retiro_externalizado: planilla mensual de retiros de fármacos Externalizado (QA-013)

QA-013 (QA 25-11-2026): cada mes CEPA sube la planilla de Externalizado (RUT, paciente,
medicamento, cantidad, fecha de retiro) y SIGE la cruza con los fármacos registrados para
marcar cada uno como Retirado, No retirado o Retiro parcial. Se guardan las filas de la
planilla por mes; volver a subir el mismo mes la reemplaza.

El downgrade borra la tabla.

Revision ID: 1610
Revises: 1600
"""
import sqlalchemy as sa
from alembic import op

revision = "1610"
down_revision = "1600"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "retiro_externalizado",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("mes", sa.String(length=7), nullable=False),
        sa.Column("fila", sa.Integer(), nullable=False),
        sa.Column("rut", sa.String(length=12), nullable=False),
        sa.Column("paciente", sa.String(length=160), nullable=True),
        sa.Column("medicamento", sa.String(length=200), nullable=False),
        sa.Column("cantidad", sa.Integer(), nullable=True),
        sa.Column("cantidad_indicada", sa.Integer(), nullable=True),
        sa.Column("fecha_retiro", sa.Date(), nullable=True),
        sa.Column("cargado_por", sa.String(length=80), nullable=False),
        sa.Column("cargado_en", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_retiro_externalizado_mes", "retiro_externalizado", ["mes"])
    op.create_index("ix_retiro_externalizado_rut", "retiro_externalizado", ["rut"])


def downgrade() -> None:
    op.drop_index("ix_retiro_externalizado_rut", table_name="retiro_externalizado")
    op.drop_index("ix_retiro_externalizado_mes", table_name="retiro_externalizado")
    op.drop_table("retiro_externalizado")
