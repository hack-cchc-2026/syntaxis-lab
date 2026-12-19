"""Conexión a Postgres y base declarativa de SQLAlchemy."""

from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager

from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

# Nombres de restricciones estables para que Alembic genere migraciones reproducibles.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


engine = create_engine(get_settings().database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """Dependencia de FastAPI: una sesión por request."""
    with SessionLocal() as session:
        yield session


AbrirSesion = Callable[[], AbstractContextManager[Session]]


def get_abrir_sesion() -> AbrirSesion:
    """Dependencia para trabajo que sigue después de responder (SSE): abre su propia sesión."""
    return SessionLocal
