"""Resultado del agente de terreno en el reporte: causa de no avance y salida validada.

Change add-edp-review, tarea 2.2. Sin tablas nuevas: `reporte` ya tiene RLS activo (0005).

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-19 16:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("reporte", sa.Column("causa_no_avance_id", sa.Integer(), nullable=True))
    op.add_column(
        "reporte",
        sa.Column(
            "resultado",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=True,
        ),
    )
    op.create_foreign_key(
        op.f("fk_reporte_causa_no_avance_id_causa_no_avance"),
        "reporte",
        "causa_no_avance",
        ["causa_no_avance_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_reporte_causa_no_avance_id_causa_no_avance"), "reporte", type_="foreignkey"
    )
    op.drop_column("reporte", "resultado")
    op.drop_column("reporte", "causa_no_avance_id")
