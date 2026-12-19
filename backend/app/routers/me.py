"""GET /me: persona, perfiles por proyecto y permisos efectivos (RF-ROL-01, RF-ROL-04)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.acceso import permisos_efectivos, persona_actual
from app.db import get_db
from app.models import Perfil, Persona, Proyecto, Rol

router = APIRouter(tags=["acceso"])


class PersonaOut(BaseModel):
    id: int
    nombre: str
    correo: str


class ProyectoPerfilOut(BaseModel):
    id: int
    codigo: str
    nombre: str
    roles: list[str]


class PermisoOut(BaseModel):
    modulo: str
    acciones: list[str]


class MeOut(BaseModel):
    persona: PersonaOut
    proyectos: list[ProyectoPerfilOut]
    proyecto_activo: int | None
    roles: list[str]
    permisos: list[PermisoOut]


@router.get("/me", response_model=MeOut)
def me(
    persona: Annotated[Persona, Depends(persona_actual)],
    db: Annotated[Session, Depends(get_db)],
    proyecto_id: int | None = None,
) -> MeOut:
    """Usuario actual. `proyecto_id` elige el proyecto activo (por omisión, el más antiguo)."""
    filas = db.execute(
        select(Proyecto, Rol)
        .join(Perfil, Perfil.proyecto_id == Proyecto.id)
        .join(Rol, Rol.id == Perfil.rol_id)
        .where(Perfil.persona_id == persona.id)
        .order_by(Proyecto.id, Rol.nombre)
    ).all()

    proyectos: dict[int, ProyectoPerfilOut] = {}
    rol_ids: dict[int, list[int]] = {}
    for proyecto, rol in filas:
        item = proyectos.setdefault(
            proyecto.id,
            ProyectoPerfilOut(
                id=proyecto.id, codigo=proyecto.codigo, nombre=proyecto.nombre, roles=[]
            ),
        )
        item.roles.append(rol.nombre)
        rol_ids.setdefault(proyecto.id, []).append(rol.id)

    if proyecto_id is None:
        activo = next(iter(proyectos), None)
    elif proyecto_id in proyectos:
        activo = proyecto_id
    else:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Proyecto no encontrado")

    permisos = permisos_efectivos(db, rol_ids.get(activo, [])) if activo else {}
    return MeOut(
        persona=PersonaOut(id=persona.id, nombre=persona.nombre, correo=persona.correo),
        proyectos=list(proyectos.values()),
        proyecto_activo=activo,
        roles=proyectos[activo].roles if activo else [],
        permisos=[PermisoOut(modulo=m, acciones=a) for m, a in permisos.items()],
    )
