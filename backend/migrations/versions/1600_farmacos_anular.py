"""esquema_indicacion.anulada y seguim_tratamiento.anulado (Q-020 / Q-021, QA 25-11)

Gestión de fármacos permite corregir o anular un registro cargado por error. Anular no
borra: la fila queda marcada y fuera de los reportes. Los registros existentes quedan en
false. El downgrade elimina ambas columnas.

Revision ID: 1600
Revises: 1590
"""
import sqlalchemy as sa
from alembic import op

revision = "1600"
down_revision = "1590"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "esquema_indicacion",
        sa.Column("anulada", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "seguim_tratamiento",
        sa.Column("anulado", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("seguim_tratamiento", "anulado")
    op.drop_column("esquema_indicacion", "anulada")
