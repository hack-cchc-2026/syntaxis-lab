"""Cierra las tablas de acceso a la API de datos de Supabase.

Supabase publica el esquema public por PostgREST y GraphQL, y por defecto da
todos los privilegios a los roles anon y authenticated sobre las tablas nuevas.
La app no usa esa API: todo pasa por el backend, que conecta como dueño de las
tablas. Por eso cada tabla queda con RLS activo, sin políticas y sin privilegios
para esos roles, y las tablas futuras de este esquema nacen sin privilegios para
ellos. En un Postgres sin esos roles (CI, pruebas) solo se activa RLS.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-19
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLAS = (
    "persona",
    "rol",
    "permiso",
    "proyecto",
    "perfil",
    "auditoria",
    "invitacion",
    "alembic_version",
)
ROLES_API = ("anon", "authenticated")


def _para_roles_api(sentencias: list[str]) -> None:
    """Ejecuta las sentencias solo para los roles de la API que existan."""
    for rol in ROLES_API:
        cuerpo = "\n".join(s.format(rol=rol) for s in sentencias)
        op.execute(
            f"""
            DO $$
            BEGIN
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{rol}') THEN
                    {cuerpo}
                END IF;
            END
            $$;
            """
        )


def upgrade() -> None:
    for tabla in TABLAS:
        op.execute(f"ALTER TABLE {tabla} ENABLE ROW LEVEL SECURITY")
    _para_roles_api(
        [f"REVOKE ALL ON TABLE {tabla} FROM {{rol}};" for tabla in TABLAS]
        + [
            "REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM {rol};",
            "ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM {rol};",
            "ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON SEQUENCES FROM {rol};",
        ]
    )


def downgrade() -> None:
    _para_roles_api(
        [
            "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO {rol};",
            "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO {rol};",
            "GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO {rol};",
        ]
        + [f"GRANT ALL ON TABLE {tabla} TO {{rol}};" for tabla in TABLAS]
    )
    for tabla in TABLAS:
        op.execute(f"ALTER TABLE {tabla} DISABLE ROW LEVEL SECURITY")
