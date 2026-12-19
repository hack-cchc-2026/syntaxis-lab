"""Las migraciones crean las tablas y coinciden con los modelos.

add-auth-roles 1.4 y add-master-data 1.1; toda tabla queda cerrada a la API de datos.
"""

from collections.abc import Iterator

import pytest
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import Engine, create_engine, inspect
from sqlalchemy.exc import IntegrityError

from alembic import command
from app.db import Base

TABLAS = {
    "persona",
    "rol",
    "permiso",
    "proyecto",
    "perfil",
    "auditoria",
    "invitacion",
    "empresa",
    "contrato",
    "partida",
    "turno",
    "cuadrilla",
    "cuadrilla_turno",
    "cwa",
    "cwp",
    "iwp",
    "causa_no_avance",
    "dia_no_laborable",
    "plantilla_bmp",
    "bmp",
    "sub_etapa",
    "indice_uf",
    "reporte",
    "evidencia",
    "avance_propuesto",
    "edp",
    "edp_linea",
}
ROLES_API = ("anon", "authenticated")


def _simular_roles_de_supabase(eng: Engine) -> None:
    """Crea los roles de la API de datos con los privilegios por defecto de Supabase."""
    with eng.begin() as conn:
        for rol in ROLES_API:
            conn.exec_driver_sql(
                f"DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{rol}') "
                f"THEN CREATE ROLE {rol} NOLOGIN; END IF; END $$"
            )
            conn.exec_driver_sql(
                f"ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO {rol}"
            )
            conn.exec_driver_sql(
                f"ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO {rol}"
            )


@pytest.fixture(scope="module")
def engine(db_url: str, alembic_cfg: Config) -> Iterator[Engine]:
    eng = create_engine(db_url)
    command.downgrade(alembic_cfg, "base")
    _simular_roles_de_supabase(eng)
    command.upgrade(alembic_cfg, "head")
    yield eng
    eng.dispose()


def test_upgrade_crea_tablas_de_acceso(engine: Engine) -> None:
    assert TABLAS <= set(inspect(engine).get_table_names())


def test_modelos_y_migracion_coinciden(engine: Engine) -> None:
    with engine.connect() as conn:
        diferencias = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert diferencias == []


def test_permiso_rechaza_accion_desconocida(engine: Engine) -> None:
    with engine.begin() as conn:
        rol_id = conn.exec_driver_sql(
            "INSERT INTO rol (nombre) VALUES ('rol_prueba') RETURNING id"
        ).scalar_one()
    with pytest.raises(IntegrityError), engine.begin() as conn:
        conn.exec_driver_sql(
            "INSERT INTO permiso (rol_id, modulo, accion) VALUES (%s, 'bmp', 'borrar')",
            (rol_id,),
        )
    with engine.begin() as conn:
        conn.exec_driver_sql("DELETE FROM rol WHERE id = %s", (rol_id,))


def test_rls_activo_en_todas_las_tablas(engine: Engine) -> None:
    with engine.connect() as conn:
        sin_rls = (
            conn.exec_driver_sql(
                "SELECT c.relname FROM pg_class c "
                "JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p') "
                "AND NOT c.relrowsecurity"
            )
            .scalars()
            .all()
        )
    assert sin_rls == []


@pytest.mark.parametrize("rol", ROLES_API)
def test_api_de_datos_no_accede_a_las_tablas(engine: Engine, rol: str) -> None:
    with engine.connect() as conn:
        accesibles = (
            conn.exec_driver_sql(
                "SELECT c.relname FROM pg_class c "
                "JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p') "
                "AND has_table_privilege(%s, c.oid, "
                "'SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER')",
                (rol,),
            )
            .scalars()
            .all()
        )
    assert accesibles == []


@pytest.mark.parametrize("rol", ROLES_API)
def test_tablas_nuevas_nacen_sin_privilegios_para_la_api(engine: Engine, rol: str) -> None:
    with engine.connect() as conn:
        transaccion = conn.begin()
        conn.exec_driver_sql("CREATE TABLE tabla_nueva_prueba (id integer)")
        puede_leer = conn.exec_driver_sql(
            "SELECT has_table_privilege(%s, 'public.tabla_nueva_prueba', 'SELECT')", (rol,)
        ).scalar_one()
        transaccion.rollback()
    assert puede_leer is False


def test_downgrade_y_upgrade_son_reversibles(engine: Engine, alembic_cfg: Config) -> None:
    command.downgrade(alembic_cfg, "base")
    assert not TABLAS & set(inspect(engine).get_table_names())
    command.upgrade(alembic_cfg, "head")
    assert TABLAS <= set(inspect(engine).get_table_names())
