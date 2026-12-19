"""Rutas de los mantenedores (change add-master-data, tarea 1.2).

Permiso del módulo `mantenedores` (empresas, contratos, partidas, turnos, cuadrillas, AWP y
catálogos). El capataz no tiene acceso: estas rutas exponen precios y montos (RF-ROL-07).
"""

from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.acceso import ContextoAcceso, requiere
from app.maestros import esquemas as e
from app.maestros.crud import Db, Mantenedor, auditar, error_campo, registrar
from app.models import (
    CausaNoAvance,
    Contrato,
    Cuadrilla,
    CuadrillaTurno,
    Cwa,
    Cwp,
    DiaNoLaborable,
    Empresa,
    Iwp,
    Partida,
    Perfil,
    Persona,
    Proyecto,
    Rol,
    Turno,
)

router = APIRouter()


def _turno_valido(valores: dict[str, Any]) -> list[tuple[str, str]]:
    if valores.get("inicio") is not None and valores.get("inicio") == valores.get("fin"):
        return [("fin", "El término debe ser distinto del inicio")]
    return []


MANTENEDORES = [
    Mantenedor(
        modelo=Empresa,
        ruta="empresas",
        etiqueta="la empresa",
        Crear=e.EmpresaCrear,
        Leer=e.EmpresaLeer,
        campo_padre=None,
        unico=("rut",),
        alcance_unico=None,
        orden=("razon_social",),
        describir=lambda o: f"{o.rut}: {o.razon_social}",
    ),
    Mantenedor(
        modelo=Contrato,
        ruta="contratos",
        etiqueta="el contrato",
        Crear=e.ContratoCrear,
        Leer=e.ContratoLeer,
        referencias={"mandante_id": Empresa},
    ),
    Mantenedor(
        modelo=Partida,
        ruta="partidas",
        etiqueta="la partida",
        Crear=e.PartidaCrear,
        Leer=e.PartidaLeer,
        ruta_padre="contratos",
        modelo_padre=Contrato,
        campo_padre="contrato_id",
        alcance_unico="contrato_id",
        describir=lambda o: f"{o.codigo}: {o.descripcion}",
    ),
    Mantenedor(
        modelo=Turno,
        ruta="turnos",
        etiqueta="el turno",
        Crear=e.TurnoCrear,
        Leer=e.TurnoLeer,
        orden=("inicio",),
        validar=_turno_valido,
    ),
    Mantenedor(
        modelo=Cuadrilla,
        ruta="cuadrillas",
        etiqueta="la cuadrilla",
        Crear=e.CuadrillaCrear,
        Leer=e.CuadrillaLeer,
    ),
    Mantenedor(
        modelo=CuadrillaTurno,
        ruta="asignaciones",
        etiqueta="una asignación de la cuadrilla al",
        Crear=e.AsignacionCrear,
        Leer=e.AsignacionLeer,
        ruta_padre="cuadrillas",
        modelo_padre=Cuadrilla,
        campo_padre="cuadrilla_id",
        unico=("turno_id",),
        alcance_unico="cuadrilla_id",
        referencias={"turno_id": Turno, "capataz_id": Persona},
        rol_requerido={"capataz_id": "capataz"},
        orden=("turno_id",),
        describir=lambda o: "turno",
    ),
    Mantenedor(modelo=Cwa, ruta="cwas", etiqueta="el CWA", Crear=e.CwaCrear, Leer=e.CwaLeer),
    Mantenedor(
        modelo=Cwp,
        ruta="cwps",
        etiqueta="el CWP",
        Crear=e.CwpCrear,
        Leer=e.CwpLeer,
        referencias={"cwa_id": Cwa},
    ),
    Mantenedor(
        modelo=Iwp,
        ruta="iwps",
        etiqueta="el IWP",
        Crear=e.IwpCrear,
        Leer=e.IwpLeer,
        referencias={"cwp_id": Cwp, "partida_id": Partida, "cuadrilla_id": Cuadrilla},
    ),
    Mantenedor(
        modelo=CausaNoAvance,
        ruta="causas-no-avance",
        etiqueta="la causa",
        Crear=e.CausaCrear,
        Leer=e.CausaLeer,
    ),
    Mantenedor(
        modelo=DiaNoLaborable,
        ruta="dias-no-laborables",
        etiqueta="el día no laborable",
        Crear=e.DiaNoLaborableCrear,
        Leer=e.DiaNoLaborableLeer,
        unico=("fecha",),
        orden=("fecha",),
        describir=lambda o: f"{o.fecha:%d-%m-%Y}: {o.motivo}",
    ),
]

for mantenedor in MANTENEDORES:
    registrar(router, mantenedor)


# --- Proyecto y partidas del proyecto ------------------------------------------------------


@router.get("/proyectos/{proyecto_id}", response_model=e.ProyectoLeer, tags=["proyectos"])
def ver_proyecto(
    proyecto_id: int,
    _ctx: Annotated[ContextoAcceso, Depends(requiere("mantenedores", "ver"))],
    db: Db,
) -> Any:
    return db.get(Proyecto, proyecto_id)


@router.patch("/proyectos/{proyecto_id}", response_model=e.ProyectoLeer, tags=["proyectos"])
def editar_proyecto(
    proyecto_id: int,
    datos: e.ProyectoEditar,
    ctx: Annotated[ContextoAcceso, Depends(requiere("mantenedores", "editar"))],
    db: Db,
) -> Any:
    proyecto = db.get(Proyecto, proyecto_id)
    if proyecto is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Proyecto no encontrado")
    cambios = datos.model_dump(exclude_unset=True)
    if cambios.get("nombre", "") is None:
        raise error_campo(422, "nombre", "Es obligatorio", "missing")
    mandante_id = cambios.get("mandante_id")
    if mandante_id is not None and db.get(Empresa, mandante_id) is None:
        raise error_campo(422, "mandante_id", "No existe en este proyecto", "referencia")
    inicio = cambios.get("inicio", proyecto.inicio)
    termino = cambios.get("termino", proyecto.termino)
    if isinstance(inicio, date) and isinstance(termino, date) and termino < inicio:
        raise error_campo(422, "termino", "El término debe ser posterior al inicio", "regla")
    antes = e.ProyectoLeer.model_validate(proyecto).model_dump(mode="json")
    for campo, valor in cambios.items():
        setattr(proyecto, campo, valor)
    db.flush()
    despues = e.ProyectoLeer.model_validate(proyecto).model_dump(mode="json")
    auditar(db, ctx.persona, "proyecto", proyecto_id, "editar", antes, despues)
    db.commit()
    db.refresh(proyecto)
    return proyecto


@router.get(
    "/proyectos/{proyecto_id}/partidas",
    response_model=list[e.PartidaLeer],
    tags=["partidas"],
)
def listar_partidas_del_proyecto(
    proyecto_id: int,
    _ctx: Annotated[ContextoAcceso, Depends(requiere("mantenedores", "ver"))],
    db: Db,
    incluir_inactivos: bool = False,
) -> Any:
    """Todas las partidas de los contratos del proyecto (para elegir en IWP y BMP)."""
    consulta = select(Partida).where(Partida.proyecto_id == proyecto_id)
    if not incluir_inactivos:
        consulta = consulta.where(Partida.activo.is_(True))
    return db.scalars(consulta.order_by(Partida.contrato_id, Partida.codigo)).all()


@router.get(
    "/proyectos/{proyecto_id}/personas",
    response_model=list[e.PersonaDelProyecto],
    tags=["personas"],
)
def listar_personas_del_proyecto(
    proyecto_id: int,
    _ctx: Annotated[ContextoAcceso, Depends(requiere("mantenedores", "ver"))],
    db: Db,
) -> list[e.PersonaDelProyecto]:
    """Personas con algún rol en el proyecto (por ejemplo, para elegir el capataz de un turno)."""
    return personas_del_proyecto(db, proyecto_id)


def personas_del_proyecto(db: Session, proyecto_id: int) -> list[e.PersonaDelProyecto]:
    filas = db.execute(
        select(Persona, Rol.nombre)
        .join(Perfil, Perfil.persona_id == Persona.id)
        .join(Rol, Rol.id == Perfil.rol_id)
        .where(Perfil.proyecto_id == proyecto_id)
        .order_by(Persona.nombre, Rol.nombre)
    ).all()
    personas: dict[int, e.PersonaDelProyecto] = {}
    for persona, rol in filas:
        if persona.id not in personas:
            personas[persona.id] = e.PersonaDelProyecto(
                id=persona.id,
                nombre=persona.nombre,
                correo=persona.correo,
                telefono=persona.telefono,
                activo=persona.activo,
                roles=[],
            )
        personas[persona.id].roles.append(rol)
    return list(personas.values())
