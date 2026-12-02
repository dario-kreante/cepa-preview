"""caso_ept: datos de seguimiento para Ambulatorio y fechas de entrevista (QA 25-11)

QA-014 y Q-023c..g (documento QA del 25-11-2026):

- ``caso_ept.folio_ept`` (String 40): folio de la solicitud EPT.
- ``caso_ept.observaciones`` (Text): agentes hostiles, informantes… (Q-023f).
- ``caso_ept.informe_realizado`` (Boolean, null = sin registrar): informe EPT Sí/No.
- ``caso_ept.aplica_portal`` (Boolean, null = Sí): plazo y alerta del portal ISL (Q-023g).
- ``caso_ept.portal_peritaje`` (Boolean, null = sin registrar): carga en el portal de peritaje;
  solo aplica en Biobío y La Araucanía (QA-014).
- ``caso_ept.obstaculizaciones`` (Text).
- Tabla ``entrevista_ept`` (caso_ept_id, fecha): una fila por entrevista (Q-023e).

Los casos existentes quedan con todo en NULL. El downgrade borra la tabla y las columnas.

Revision ID: 1590
Revises: 1580
"""
import sqlalchemy as sa
from alembic import op

revision = "1590"
down_revision = "1580"
branch_labels = None
depends_on = None

_COLUMNAS = (
    ("folio_ept", sa.String(length=40)),
    ("observaciones", sa.Text()),
    ("informe_realizado", sa.Boolean()),
    ("aplica_portal", sa.Boolean()),
    ("portal_peritaje", sa.Boolean()),
    ("obstaculizaciones", sa.Text()),
)


def upgrade() -> None:
    for nombre, tipo in _COLUMNAS:
        op.add_column("caso_ept", sa.Column(nombre, tipo, nullable=True))
    op.create_table(
        "entrevista_ept",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), primary_key=True),
        sa.Column("caso_ept_id", sa.BigInteger(), sa.ForeignKey("caso_ept.id"), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_entrevista_ept_caso_ept_id", "entrevista_ept", ["caso_ept_id"])
    op.create_index("ix_entrevista_ept_fecha", "entrevista_ept", ["fecha"])


def downgrade() -> None:
    op.drop_index("ix_entrevista_ept_fecha", table_name="entrevista_ept")
    op.drop_index("ix_entrevista_ept_caso_ept_id", table_name="entrevista_ept")
    op.drop_table("entrevista_ept")
    for nombre, _ in reversed(_COLUMNAS):
        op.drop_column("caso_ept", nombre)
