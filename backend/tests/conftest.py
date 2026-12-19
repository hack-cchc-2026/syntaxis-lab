"""Fixtures comunes.

Las pruebas con base de datos usan TEST_DATABASE_URL (una base aparte, porque se
migra desde cero). Sin esa variable se saltan, salvo con REQUIRE_TEST_DB=1 (CI).
Cada prueba corre dentro de una transacción que se deshace al final.
"""

import os
import uuid
from collections.abc import Callable, Iterator
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import jwt
import pytest
from alembic.config import Config
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from alembic import command
from app.agente import cola
from app.auth import VerificadorJWT, obtener_verificador
from app.db import get_abrir_sesion, get_db
from app.main import create_app
from app.models import Perfil, Persona, Proyecto
from app.seed import sembrar_roles_y_permisos

BACKEND = Path(__file__).resolve().parents[1]
ISSUER = "http://supabase.prueba/auth/v1"


@pytest.fixture(scope="session")
def db_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        if os.environ.get("REQUIRE_TEST_DB") == "1":
            pytest.fail("REQUIRE_TEST_DB=1 pero falta TEST_DATABASE_URL")
        pytest.skip("Sin TEST_DATABASE_URL: se omiten las pruebas con base de datos")
    return url


@pytest.fixture(scope="session")
def alembic_cfg(db_url: str) -> Config:
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", db_url.replace("%", "%%"))
    return cfg


@pytest.fixture(scope="session")
def motor(db_url: str, alembic_cfg: Config) -> Iterator[Engine]:
    command.upgrade(alembic_cfg, "head")
    eng = create_engine(db_url)
    yield eng
    eng.dispose()


@pytest.fixture
def db(motor: Engine) -> Iterator[Session]:
    conexion = motor.connect()
    transaccion = conexion.begin()
    sesion = Session(bind=conexion, join_transaction_mode="create_savepoint")
    yield sesion
    sesion.close()
    transaccion.rollback()
    conexion.close()


@pytest.fixture(autouse=True)
def cola_vacia() -> Iterator[None]:
    """Las ejecuciones del agente viven en memoria por id de reporte. test_migraciones reinicia
    las secuencias: un id puede repetirse entre pruebas y no debe heredar la ejecución anterior."""
    cola._ejecuciones.clear()
    yield
    cola._ejecuciones.clear()


@pytest.fixture(scope="session")
def clave_privada() -> ec.EllipticCurvePrivateKey:
    return ec.generate_private_key(ec.SECP256R1())


@pytest.fixture
def app(db: Session, clave_privada: ec.EllipticCurvePrivateKey) -> FastAPI:
    aplicacion = create_app()
    aplicacion.dependency_overrides[get_db] = lambda: db
    # El SSE abre su propia sesión; en las pruebas usa la de la transacción de la prueba.
    aplicacion.dependency_overrides[get_abrir_sesion] = lambda: lambda: nullcontext(db)
    aplicacion.dependency_overrides[obtener_verificador] = lambda: VerificadorJWT(
        issuer=ISSUER, clave_publica=clave_privada.public_key()
    )
    return aplicacion


@pytest.fixture
def cliente(app: FastAPI) -> TestClient:
    return TestClient(app)


Firmador = Callable[..., str]


@pytest.fixture
def firmar(clave_privada: ec.EllipticCurvePrivateKey) -> Firmador:
    """Crea un JWT como los de Supabase, firmado con ES256."""

    def _firmar(
        sub: uuid.UUID | str | None = None,
        email: str | None = None,
        vence_en: timedelta = timedelta(hours=1),
        **extra: Any,
    ) -> str:
        ahora = datetime.now(UTC)
        claims: dict[str, Any] = {
            "sub": str(sub or uuid.uuid4()),
            "email": email,
            "aud": "authenticated",
            "iss": ISSUER,
            "role": "authenticated",
            "iat": ahora,
            "exp": ahora + vence_en,
        }
        claims.update(extra)
        return jwt.encode(claims, clave_privada, algorithm="ES256", headers={"kid": "prueba"})

    return _firmar


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def roles(db: Session) -> dict[str, Any]:
    return sembrar_roles_y_permisos(db)


@pytest.fixture
def proyectos(db: Session) -> dict[str, Proyecto]:
    pcs = Proyecto(codigo="PCS", nombre="Planta Concentradora Sur")
    acn = Proyecto(codigo="ACN", nombre="Ampliación Chancado Norte")
    db.add_all([pcs, acn])
    db.flush()
    return {"PCS": pcs, "ACN": acn}


@pytest.fixture
def crear_persona(
    db: Session, roles: dict[str, Any], proyectos: dict[str, Proyecto]
) -> Callable[..., Persona]:
    """Persona con cuenta enlazada y sus perfiles {codigo_proyecto: rol}."""

    def _crear(correo: str, perfiles: dict[str, str], enlazada: bool = True) -> Persona:
        persona = Persona(
            nombre=correo.split("@")[0],
            correo=correo,
            auth_uid=uuid.uuid4() if enlazada else None,
        )
        db.add(persona)
        db.flush()
        for codigo, rol in perfiles.items():
            db.add(
                Perfil(
                    persona_id=persona.id,
                    proyecto_id=proyectos[codigo].id,
                    rol_id=roles[rol].id,
                )
            )
        db.flush()
        return persona

    return _crear


@pytest.fixture
def como(firmar: Firmador, crear_persona: Callable[..., Persona]) -> Callable[..., dict[str, str]]:
    """Cabeceras de una persona nueva con `rol` en el proyecto dado (por defecto PCS)."""

    def _como(rol: str, proyecto: str = "PCS") -> dict[str, str]:
        correo = f"{rol}.{uuid.uuid4().hex[:6]}@prueba.example"
        persona = crear_persona(correo, {proyecto: rol})
        return auth(firmar(sub=persona.auth_uid, email=correo))

    return _como
