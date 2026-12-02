"""Reintegro: verificación y conocimiento de medidas; alerta de licencia sin reintegro (QA-010)

Documento QA del 25-11-2026:
- QA-010b: ``caso_reintegro.verificacion_medidas`` (Boolean, null = sin registrar), editable.
- QA-010c: ``control_medico.medidas_mitigacion`` y ``control_medico.verificacion_medidas``
  (texto de los campos «Medidas de mitigación» y «Verificación de medidas» de la ficha en
  SALUTEM). Se llenan en el próximo ``salutem_sync vincular --todo``.
- Q-018: ``ingreso.ingreso_anterior_id`` (FK a ingreso, null): el folio que reemplazó una
  nueva DIEP; un ingreso tiene a lo más un sucesor.
- QA-010a: siembra ``config_alerta`` con ``licencia_sin_reintegro`` (activa, 90 días de licencia
  acumulados; el 23-11 se habló de 45: se cambia en la configuración de alertas).

El downgrade borra las columnas, la configuración y las alertas de ese tipo.

Revision ID: 1620
Revises: 1610
"""
from datetime import datetime, timezone

import sqlalchemy as sa
from alembic import op

revision = "1620"
down_revision = "1610"
branch_labels = None
depends_on = None

TIPO = "licencia_sin_reintegro"


def upgrade() -> None:
    op.add_column("ingreso", sa.Column("ingreso_anterior_id", sa.BigInteger(), nullable=True))
    op.create_foreign_key(
        "fk_ingreso_ingreso_anterior", "ingreso", "ingreso", ["ingreso_anterior_id"], ["id"]
    )
    op.create_index("ix_ingreso_ingreso_anterior_id", "ingreso", ["ingreso_anterior_id"])
    op.add_column("caso_reintegro", sa.Column("verificacion_medidas", sa.Boolean(), nullable=True))
    op.add_column("control_medico", sa.Column("medidas_mitigacion", sa.String(length=300), nullable=True))
    op.add_column("control_medico", sa.Column("verificacion_medidas", sa.String(length=20), nullable=True))
    config = sa.table(
        "config_alerta",
        sa.column("tipo", sa.String),
        sa.column("dias", sa.Integer),
        sa.column("habiles", sa.Boolean),
        sa.column("activo", sa.Boolean),
        sa.column("actualizado_por", sa.String),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(
        config,
        [{
            "tipo": TIPO, "dias": 90, "habiles": False, "activo": True,
            "actualizado_por": "migracion", "updated_at": datetime.now(timezone.utc),
        }],
    )


def downgrade() -> None:
    op.execute(f"DELETE FROM alerta_notif WHERE tipo = '{TIPO}'")
    op.execute(f"DELETE FROM config_alerta WHERE tipo = '{TIPO}'")
    op.drop_column("control_medico", "verificacion_medidas")
    op.drop_column("control_medico", "medidas_mitigacion")
    op.drop_column("caso_reintegro", "verificacion_medidas")
    op.drop_index("ix_ingreso_ingreso_anterior_id", table_name="ingreso")
    op.drop_constraint("fk_ingreso_ingreso_anterior", "ingreso", type_="foreignkey")
    op.drop_column("ingreso", "ingreso_anterior_id")
