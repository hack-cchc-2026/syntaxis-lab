"""Semilla sintética: roles, permisos, proyectos, personas por rol y la obra de la demo.

Uso (desde backend/):
    uv run python -m app.seed            # roles, permisos, proyectos y personas
    uv run python -m app.seed --auth     # además crea los usuarios en Supabase Auth

Todos los datos son ficticios (repositorio público). Es idempotente: no borra nada y
solo agrega lo que falta; los permisos editados por el administrador se respetan.
"""

import argparse
import os
import sys
from urllib.parse import urlparse

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal
from app.matriz import ROLES, permisos_iniciales
from app.models import Perfil, Permiso, Persona, Proyecto, Rol
from app.seed_edp import reiniciar_estado_de_pago
from app.seed_obra import sembrar_obra

PROYECTOS: list[tuple[str, str, str]] = [
    ("PCS", "Planta Concentradora Sur", "Camino a planta km 12, Región de Antofagasta"),
    ("ACN", "Ampliación Chancado Norte", "Sector industrial norte, Región de Atacama"),
]

# (nombre, correo, [(proyecto, rol)]). Nombres y correos ficticios (.example, RFC 2606).
PERSONAS: list[tuple[str, str, list[tuple[str, str]]]] = [
    ("Valentina Soto", "admin@pcs.example", [("PCS", "admin"), ("ACN", "admin")]),
    ("Andrés Muñoz", "gerencia@pcs.example", [("PCS", "gerencia")]),
    ("Carolina Fuentes", "ot@pcs.example", [("PCS", "oficina_tecnica"), ("ACN", "lectura")]),
    ("Felipe Araya", "planificacion@pcs.example", [("PCS", "planificacion")]),
    ("Jorge Castillo", "capataz.dia@pcs.example", [("PCS", "capataz")]),
    ("Luis Pizarro", "capataz.noche@pcs.example", [("PCS", "capataz")]),
    ("Paula Herrera", "mandante@pcs.example", [("PCS", "mandante")]),
    ("Diego Vargas", "lectura@pcs.example", [("PCS", "lectura")]),
]

CLAVE_LOCAL = "edp0hh-local"


def sembrar_roles_y_permisos(db: Session) -> dict[str, Rol]:
    roles = {r.nombre: r for r in db.scalars(select(Rol)).all()}
    for nombre, descripcion in ROLES.items():
        if nombre not in roles:
            roles[nombre] = Rol(nombre=nombre, descripcion=descripcion)
            db.add(roles[nombre])
    db.flush()

    existentes = {(p.rol_id, p.modulo, p.accion) for p in db.scalars(select(Permiso)).all()}
    for rol, modulo, accion in permisos_iniciales():
        clave = (roles[rol].id, modulo, accion)
        if clave not in existentes:
            db.add(Permiso(rol_id=roles[rol].id, modulo=modulo, accion=accion))
    db.flush()
    return roles


def sembrar_demo(db: Session) -> None:
    roles = sembrar_roles_y_permisos(db)

    proyectos = {p.codigo: p for p in db.scalars(select(Proyecto)).all()}
    for codigo, nombre, direccion in PROYECTOS:
        if codigo not in proyectos:
            proyectos[codigo] = Proyecto(codigo=codigo, nombre=nombre, direccion=direccion)
            db.add(proyectos[codigo])
    db.flush()

    for nombre, correo, perfiles in PERSONAS:
        persona = db.scalar(select(Persona).where(Persona.correo == correo))
        if persona is None:
            persona = Persona(nombre=nombre, correo=correo)
            db.add(persona)
            db.flush()
        actuales = {
            (p.proyecto_id, p.rol_id)
            for p in db.scalars(select(Perfil).where(Perfil.persona_id == persona.id)).all()
        }
        for codigo, rol in perfiles:
            clave = (proyectos[codigo].id, roles[rol].id)
            if clave not in actuales:
                db.add(Perfil(persona_id=persona.id, proyecto_id=clave[0], rol_id=clave[1]))
    db.flush()
    sembrar_obra(db, proyectos, roles)
    db.commit()


def cabeceras_admin(clave_api: str) -> dict[str, str]:
    """Cabeceras para la API de administración de Supabase Auth.

    La clave secreta nueva (sb_secret_...) no es un JWT: va solo en `apikey`. La service_role
    heredada es un JWT y además va como Bearer.
    """
    if clave_api.startswith("sb_"):
        return {"apikey": clave_api}
    return {"apikey": clave_api, "Authorization": f"Bearer {clave_api}"}


def crear_usuarios_auth(clave: str) -> None:
    """Crea en Supabase Auth un usuario por persona sintética (correo confirmado)."""
    settings = get_settings()
    clave_api = settings.supabase_secret_key or settings.supabase_service_role_key
    if not clave_api:
        sys.exit(
            "Falta SUPABASE_SECRET_KEY en backend/.env (la clave secreta sb_secret_...; "
            "en local la muestra `npx supabase status`)."
        )
    url = f"{settings.supabase_url.rstrip('/')}/auth/v1/admin/users"
    cabeceras = cabeceras_admin(clave_api)
    with httpx.Client(timeout=10) as cliente:
        for _, correo, _ in PERSONAS:
            respuesta = cliente.post(
                url,
                headers=cabeceras,
                json={"email": correo, "password": clave, "email_confirm": True},
            )
            if respuesta.status_code in (200, 201):
                print(f"  creado {correo}")
            elif respuesta.status_code == 422:
                print(f"  ya existía {correo}")
            else:
                respuesta.raise_for_status()


def _clave_semilla() -> str:
    clave = os.environ.get("SEED_PASSWORD")
    if clave:
        return clave
    host = urlparse(get_settings().supabase_url).hostname
    if host in ("127.0.0.1", "localhost", "host.docker.internal"):
        return CLAVE_LOCAL
    sys.exit("Define SEED_PASSWORD para crear usuarios en un Supabase que no es local.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--auth", action="store_true", help="crear usuarios en Supabase Auth")
    parser.add_argument(
        "--reiniciar-edp",
        action="store_true",
        help="borra EDP, avances y reportes de la obra y vuelve a la historia de la demo",
    )
    args = parser.parse_args()

    with SessionLocal() as db:
        if args.reiniciar_edp:
            for proyecto in db.scalars(select(Proyecto)):
                reiniciar_estado_de_pago(db, proyecto)
        sembrar_demo(db)
    print(
        f"Semilla lista: {len(ROLES)} roles, {len(PROYECTOS)} proyectos, {len(PERSONAS)} personas"
        " con ingreso y la obra de la demo (contrato, partidas con BMP, cuadrillas y AWP)"
    )
    if args.auth:
        crear_usuarios_auth(_clave_semilla())


if __name__ == "__main__":
    main()
