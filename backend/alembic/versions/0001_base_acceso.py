"""Base de acceso: persona, rol, permiso, proyecto, perfil y auditoría.

Revision ID: 0001
Revises:
Create Date: 2026-12-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSON_VARIANT = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "persona",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column("correo", sa.String(length=254), nullable=False),
        sa.Column("telefono", sa.String(length=20), nullable=True),
        sa.Column("auth_uid", sa.Uuid(), nullable=True),
        sa.Column("activo", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_persona")),
        sa.UniqueConstraint("auth_uid", name=op.f("uq_persona_auth_uid")),
        sa.UniqueConstraint("correo", name=op.f("uq_persona_correo")),
    )
    op.create_table(
        "rol",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.String(length=40), nullable=False),
        sa.Column("descripcion", sa.String(length=200), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rol")),
        sa.UniqueConstraint("nombre", name=op.f("uq_rol_nombre")),
    )
    op.create_table(
        "proyecto",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("codigo", sa.String(length=20), nullable=False),
        sa.Column("nombre", sa.String(length=160), nullable=False),
        sa.Column("direccion", sa.String(length=240), nullable=True),
        sa.Column("inicio", sa.Date(), nullable=True),
        sa.Column("termino", sa.Date(), nullable=True),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_proyecto")),
        sa.UniqueConstraint("codigo", name=op.f("uq_proyecto_codigo")),
    )
    op.create_table(
        "permiso",
        sa.Column("rol_id", sa.Integer(), nullable=False),
        sa.Column("modulo", sa.String(length=40), nullable=False),
        sa.Column("accion", sa.String(length=10), nullable=False),
        sa.CheckConstraint(
            "accion IN ('ver', 'crear', 'editar', 'aprobar', 'eliminar')",
            name=op.f("ck_permiso_accion_valida"),
        ),
        sa.ForeignKeyConstraint(
            ["rol_id"], ["rol.id"], name=op.f("fk_permiso_rol_id_rol"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("rol_id", "modulo", "accion", name=op.f("pk_permiso")),
    )
    op.create_table(
        "perfil",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("persona_id", sa.Integer(), nullable=False),
        sa.Column("proyecto_id", sa.Integer(), nullable=False),
        sa.Column("rol_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["persona_id"],
            ["persona.id"],
            name=op.f("fk_perfil_persona_id_persona"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["proyecto_id"],
            ["proyecto.id"],
            name=op.f("fk_perfil_proyecto_id_proyecto"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["rol_id"], ["rol.id"], name=op.f("fk_perfil_rol_id_rol"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_perfil")),
        sa.UniqueConstraint(
            "persona_id",
            "proyecto_id",
            "rol_id",
            name=op.f("uq_perfil_persona_id_proyecto_id_rol_id"),
        ),
    )
    op.create_table(
        "auditoria",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("persona_id", sa.Integer(), nullable=True),
        sa.Column("entidad", sa.String(length=40), nullable=False),
        sa.Column("entidad_id", sa.String(length=64), nullable=False),
        sa.Column("accion", sa.String(length=20), nullable=False),
        sa.Column("antes", JSON_VARIANT, nullable=True),
        sa.Column("despues", JSON_VARIANT, nullable=True),
        sa.Column(
            "fecha",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["persona_id"],
            ["persona.id"],
            name=op.f("fk_auditoria_persona_id_persona"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_auditoria")),
    )
    op.create_index("ix_auditoria_entidad", "auditoria", ["entidad", "entidad_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_auditoria_entidad", table_name="auditoria")
    op.drop_table("auditoria")
    op.drop_table("perfil")
    op.drop_table("permiso")
    op.drop_table("proyecto")
    op.drop_table("rol")
    op.drop_table("persona")
