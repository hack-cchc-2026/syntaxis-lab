"""Las migraciones crean las tablas de acceso y coinciden con los modelos (tarea 1.4)."""

from collections.abc import Iterator

import pytest
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import Engine, create_engine, inspect
from sqlalchemy.exc import IntegrityError

from alembic import command
from app.db import Base

TABLAS = {"persona", "rol", "permiso", "proyecto", "perfil", "auditoria", "invitacion"}


@pytest.fixture(scope="module")
def engine(db_url: str, alembic_cfg: Config) -> Iterator[Engine]:
    command.downgrade(alembic_cfg, "base")
    command.upgrade(alembic_cfg, "head")
    eng = create_engine(db_url)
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


def test_downgrade_y_upgrade_son_reversibles(engine: Engine, alembic_cfg: Config) -> None:
    command.downgrade(alembic_cfg, "base")
    assert not TABLAS & set(inspect(engine).get_table_names())
    command.upgrade(alembic_cfg, "head")
    assert TABLAS <= set(inspect(engine).get_table_names())
