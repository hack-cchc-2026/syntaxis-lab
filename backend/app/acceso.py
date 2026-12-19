"""Registro cerrado, perfiles y permisos por proyecto (change add-auth-roles).

- persona_actual: resuelve la persona del token; solo entran personas registradas o
  invitadas (RF-AUT-04).
- requiere(modulo, accion): dependencia que niega con 403 lo que el rol no permite en el
  proyecto de la ruta (RF-ROL-02, RF-ROL-03). Se evalúa contra la base en cada request,
  así un cambio de permisos rige desde la request siguiente.
"""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import claims_actuales
from app.db import get_db
from app.models import Accion, Auditoria, Invitacion, Perfil, Permiso, Persona, Rol

MENSAJE_SIN_ACCESO = "Tu cuenta no tiene acceso. Pide una invitación al administrador del proyecto."


def _sin_acceso() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={"codigo": "sin_acceso", "mensaje": MENSAJE_SIN_ACCESO},
    )


def persona_actual(
    claims: Annotated[dict[str, Any], Depends(claims_actuales)],
    db: Annotated[Session, Depends(get_db)],
) -> Persona:
    try:
        auth_uid = uuid.UUID(str(claims["sub"]))
    except ValueError as error:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sesión inválida") from error

    persona = db.scalar(select(Persona).where(Persona.auth_uid == auth_uid))
    if persona is None:
        correo = str(claims.get("email") or "").strip().lower()
        persona = _primer_ingreso(db, auth_uid, correo) if correo else None
    if persona is None or not persona.activo:
        raise _sin_acceso()
    return persona


def _primer_ingreso(db: Session, auth_uid: uuid.UUID, correo: str) -> Persona | None:
    """Enlaza la cuenta de Supabase con una persona registrada o una invitación vigente."""
    registrada = db.scalar(select(Persona).where(func.lower(Persona.correo) == correo))
    if registrada is not None:
        if registrada.auth_uid is not None:
            # El correo ya está enlazado a otra cuenta de Supabase.
            return None
        registrada.auth_uid = auth_uid
        db.commit()
        return registrada

    ahora = datetime.now(UTC)
    invitaciones = db.scalars(
        select(Invitacion).where(
            func.lower(Invitacion.correo) == correo,
            Invitacion.aceptada_en.is_(None),
            Invitacion.vence_en > ahora,
        )
    ).all()
    if not invitaciones:
        return None

    persona = Persona(nombre=invitaciones[0].nombre, correo=correo, auth_uid=auth_uid)
    db.add(persona)
    db.flush()
    # Dos invitaciones al mismo proyecto y rol dan un solo perfil.
    perfiles = {(i.proyecto_id, i.rol_id) for i in invitaciones}
    for proyecto_id, rol_id in sorted(perfiles):
        db.add(Perfil(persona_id=persona.id, proyecto_id=proyecto_id, rol_id=rol_id))
    for invitacion in invitaciones:
        invitacion.aceptada_en = ahora
    db.add(
        Auditoria(
            persona_id=persona.id,
            entidad="persona",
            entidad_id=str(persona.id),
            accion="crear_por_invitacion",
            despues={"correo": correo, "invitaciones": [i.id for i in invitaciones]},
        )
    )
    db.commit()
    return persona


def roles_en_proyecto(db: Session, persona_id: int, proyecto_id: int) -> list[Rol]:
    return list(
        db.scalars(
            select(Rol)
            .join(Perfil, Perfil.rol_id == Rol.id)
            .where(Perfil.persona_id == persona_id, Perfil.proyecto_id == proyecto_id)
            .order_by(Rol.nombre)
        ).all()
    )


def permisos_efectivos(db: Session, rol_ids: list[int]) -> dict[str, list[str]]:
    """Módulo -> acciones permitidas, unión de los roles dados."""
    if not rol_ids:
        return {}
    filas = db.execute(
        select(Permiso.modulo, Permiso.accion)
        .where(Permiso.rol_id.in_(rol_ids))
        .distinct()
        .order_by(Permiso.modulo)
    ).all()
    orden = [a.value for a in Accion]
    permisos: dict[str, list[str]] = {}
    for modulo, accion in filas:
        permisos.setdefault(modulo, []).append(accion)
    return {m: sorted(a, key=orden.index) for m, a in permisos.items()}


@dataclass(frozen=True)
class ContextoAcceso:
    persona: Persona
    proyecto_id: int
    roles: list[str]


ResolverProyecto = Callable[[Request, Session], int | None]


def _proyecto_de_la_ruta(request: Request, _db: Session) -> int | None:
    valor = request.path_params.get("proyecto_id")
    return int(valor) if valor is not None else None


def requiere(
    modulo: str,
    accion: Accion | str,
    proyecto_de: ResolverProyecto = _proyecto_de_la_ruta,
) -> Callable[..., ContextoAcceso]:
    """Dependencia de FastAPI: exige `accion` sobre `modulo` en el proyecto de la request.

    Por defecto el proyecto sale del parámetro de ruta `proyecto_id`; las rutas que no lo
    tienen (por ejemplo /contratos/{id}) pasan `proyecto_de` para resolverlo.
    """
    accion = Accion(accion)

    def dependencia(
        request: Request,
        persona: Annotated[Persona, Depends(persona_actual)],
        db: Annotated[Session, Depends(get_db)],
    ) -> ContextoAcceso:
        proyecto_id = proyecto_de(request, db)
        if proyecto_id is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Proyecto no encontrado")
        roles = roles_en_proyecto(db, persona.id, proyecto_id)
        if not roles:
            # Sin perfil en el proyecto: se responde como si no existiera.
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Proyecto no encontrado")
        permitido = db.scalar(
            select(Permiso.rol_id)
            .where(
                Permiso.rol_id.in_([r.id for r in roles]),
                Permiso.modulo == modulo,
                Permiso.accion == accion.value,
            )
            .limit(1)
        )
        if permitido is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "codigo": "sin_permiso",
                    "mensaje": f"Tu rol en este proyecto no permite {accion.value} en {modulo}.",
                },
            )
        return ContextoAcceso(
            persona=persona, proyecto_id=proyecto_id, roles=[r.nombre for r in roles]
        )

    return dependencia
