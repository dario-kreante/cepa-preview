"""alerta_destinatario: quién recibe por correo cada tipo de alerta (COR-02, 01-12-2026)

Una fila por (tipo de alerta, correo). Coordinación la mantiene desde Umbrales de alerta
(reemplazos incluidos) o la importa de la planilla «Equipo administrativo CEPA-SIGE». Las
alertas siguen en el panel general; esto solo decide a quién se le envía el correo (que
sale cuando exista el SMTP de la DTI, COR-03). Sin datos sembrados.

El downgrade borra la tabla.

Revision ID: 1630
Revises: 1620
"""
import sqlalchemy as sa
from alembic import op

revision = "1630"
down_revision = "1620"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "alerta_destinatario",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("tipo", sa.String(length=40), nullable=False),
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column("correo", sa.String(length=120), nullable=False),
        sa.Column("ambito", sa.String(length=200), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("actualizado_por", sa.String(length=120), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tipo", "correo", name="uq_alerta_dest_tipo_correo"),
    )
    op.create_index("ix_alerta_destinatario_tipo", "alerta_destinatario", ["tipo"])


def downgrade() -> None:
    op.drop_index("ix_alerta_destinatario_tipo", table_name="alerta_destinatario")
    op.drop_table("alerta_destinatario")
