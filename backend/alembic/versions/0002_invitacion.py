"""Invitaciones para el registro cerrado.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "invitacion",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("correo", sa.String(length=254), nullable=False),
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column("proyecto_id", sa.Integer(), nullable=False),
        sa.Column("rol_id", sa.Integer(), nullable=False),
        sa.Column("creada_por_id", sa.Integer(), nullable=True),
        sa.Column("vence_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("aceptada_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["creada_por_id"],
            ["persona.id"],
            name=op.f("fk_invitacion_creada_por_id_persona"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["proyecto_id"],
            ["proyecto.id"],
            name=op.f("fk_invitacion_proyecto_id_proyecto"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["rol_id"], ["rol.id"], name=op.f("fk_invitacion_rol_id_rol"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_invitacion")),
    )
    op.create_index(op.f("ix_invitacion_correo"), "invitacion", ["correo"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_invitacion_correo"), table_name="invitacion")
    op.drop_table("invitacion")
