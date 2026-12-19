"""Patrón único de mantenedor (change add-master-data, tarea 1.2).

Cada entidad se declara con un `Mantenedor` y `registrar` crea sus rutas:

    GET    /{ruta_padre}/{padre_id}/{ruta}       listar (ver); ?incluir_inactivos=true
    POST   /{ruta_padre}/{padre_id}/{ruta}       crear (crear)
    GET    /{ruta}/{item_id}                     ver (ver)
    PATCH  /{ruta}/{item_id}                     editar (editar); {"activo": false} desactiva
    DELETE /{ruta}/{item_id}                     eliminar (eliminar)

Las entidades globales (sin padre, como empresa) cuelgan del proyecto también en las rutas
de cada registro: /proyectos/{padre_id}/{ruta}/{item_id}, y el permiso se mide ahí.

DELETE borra si nada referencia el registro; si algo lo referencia (una FK RESTRICT),
lo desactiva y responde {"resultado": "desactivado"} (RF de eliminación segura).
Todo cambio queda en auditoría.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, create_model
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.acceso import ContextoAcceso, requiere
from app.db import Base, get_db
from app.errores import detalle_campo
from app.models import Auditoria, Perfil, Persona, Proyecto, Rol

Db = Annotated[Session, Depends(get_db)]
Validador = Callable[[dict[str, Any]], list[tuple[str, str]]]


@dataclass
class Mantenedor:
    modelo: type[Base]
    ruta: str
    # Con artículo, para mensajes: "la partida", "el contrato".
    etiqueta: str
    Crear: type[BaseModel]
    Leer: type[BaseModel]
    ruta_padre: str = "proyectos"
    modelo_padre: type[Base] = Proyecto
    # Columna que apunta al padre; None para entidades globales.
    campo_padre: str | None = "proyecto_id"
    # Campos que no se repiten dentro de `alcance_unico` (None: en toda la tabla).
    unico: tuple[str, ...] = ("codigo",)
    alcance_unico: str | None = "proyecto_id"
    # Campo -> modelo referido; se exige que exista y sea del mismo proyecto.
    referencias: dict[str, type[Base]] = field(default_factory=dict)
    # Campo que apunta a Persona -> rol que debe tener en el proyecto (por ejemplo, capataz).
    rol_requerido: dict[str, str] = field(default_factory=dict)
    orden: tuple[str, ...] = ("codigo",)
    describir: Callable[[Any], str] = lambda o: f"{o.codigo}: {o.nombre}"
    validar: Validador | None = None
    modulo: str = "mantenedores"
    Editar: type[BaseModel] = field(init=False)

    def __post_init__(self) -> None:
        self.Editar = esquema_parcial(self.Crear, f"{self.Crear.__name__}Editar")


def esquema_parcial(Crear: type[BaseModel], nombre: str) -> type[BaseModel]:
    """Mismo esquema con todos los campos opcionales, más `activo`, para PATCH."""
    campos: dict[str, Any] = {}
    for nombre_campo, info in Crear.model_fields.items():
        tipo = info.annotation
        if info.metadata:
            tipo = Annotated[(tipo, *info.metadata)]
        campos[nombre_campo] = (tipo | None, None)
    campos["activo"] = (bool | None, None)
    return create_model(nombre, **campos)


def error_campo(status_code: int, campo: str, mensaje: str, tipo: str) -> HTTPException:
    return HTTPException(status_code, [detalle_campo(["body", campo], tipo, mensaje)])


def auditar(
    db: Session,
    persona: Persona,
    entidad: str,
    entidad_id: Any,
    accion: str,
    antes: dict[str, Any] | None,
    despues: dict[str, Any] | None,
) -> None:
    db.add(
        Auditoria(
            persona_id=persona.id,
            entidad=entidad,
            entidad_id=str(entidad_id),
            accion=accion,
            antes=antes,
            despues=despues,
        )
    )


def _columnas(modelo: type[Base]) -> set[str]:
    return {c.key for c in modelo.__table__.columns}


def validar_referencias(
    db: Session, m: Mantenedor, valores: dict[str, Any], proyecto_id: int
) -> None:
    for campo, referido in m.referencias.items():
        valor = valores.get(campo)
        if valor is None:
            continue
        if referido is Persona:
            consulta = select(Perfil.id).where(
                Perfil.persona_id == valor, Perfil.proyecto_id == proyecto_id
            )
            rol = m.rol_requerido.get(campo)
            if rol is not None:
                consulta = consulta.join(Rol, Rol.id == Perfil.rol_id).where(Rol.nombre == rol)
            if db.scalar(consulta.limit(1)) is None:
                mensaje = "No existe en este proyecto"
                if rol is not None:
                    mensaje = f"Debe tener el rol {rol} en este proyecto"
                raise error_campo(422, campo, mensaje, "referencia")
            continue
        registro = db.get(referido, valor)
        valido = registro is not None and (
            "proyecto_id" not in _columnas(referido) or registro.proyecto_id == proyecto_id
        )
        if not valido:
            raise error_campo(422, campo, "No existe en este proyecto", "referencia")


def validar_unico(db: Session, m: Mantenedor, valores: dict[str, Any], excluir: int | None) -> None:
    if not m.unico or any(valores.get(c) is None for c in m.unico):
        return
    consulta = select(m.modelo).where(*[getattr(m.modelo, c) == valores[c] for c in m.unico])
    if m.alcance_unico:
        consulta = consulta.where(getattr(m.modelo, m.alcance_unico) == valores[m.alcance_unico])
    if excluir is not None:
        consulta = consulta.where(m.modelo.id != excluir)
    existente = db.scalar(consulta.limit(1))
    if existente is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            {
                "codigo": "duplicado",
                "campo": m.unico[-1],
                "mensaje": f"Ya existe {m.etiqueta} {m.describir(existente)}",
            },
        )


def _validar_reglas(m: Mantenedor, valores: dict[str, Any]) -> None:
    if m.validar is None:
        return
    errores = m.validar(valores)
    if errores:
        raise HTTPException(
            422, [detalle_campo(["body", campo], "regla", mensaje) for campo, mensaje in errores]
        )


def _a_json(m: Mantenedor, registro: Any) -> dict[str, Any]:
    return m.Leer.model_validate(registro).model_dump(mode="json")


def eliminar_o_desactivar(db: Session, registro: Any, etiqueta: str) -> str:
    """Borra el registro; si una FK lo protege, lo desactiva."""
    try:
        with db.begin_nested():
            db.delete(registro)
            db.flush()
        return "eliminado"
    except IntegrityError as error:
        if not hasattr(registro, "activo"):
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                {
                    "codigo": "con_referencias",
                    "mensaje": f"No se puede eliminar {etiqueta}: tiene registros asociados",
                },
            ) from error
        registro.activo = False
        return "desactivado"


def registrar(router: APIRouter, m: Mantenedor) -> None:
    modelo: Any = m.modelo
    Crear, Editar, Leer = m.Crear, m.Editar, m.Leer
    es_global = m.campo_padre is None
    ruta_lista = f"/{m.ruta_padre}/{{padre_id}}/{m.ruta}"
    ruta_item = f"{ruta_lista}/{{item_id}}" if es_global else f"/{m.ruta}/{{item_id}}"
    etiquetas: list[str | Any] = [m.ruta]

    def _id(request: Request, nombre: str) -> int | None:
        try:
            return int(request.path_params[nombre])
        except (KeyError, ValueError):
            return None

    def proyecto_del_padre(request: Request, db: Session) -> int | None:
        padre_id = _id(request, "padre_id")
        if padre_id is None or m.modelo_padre is Proyecto:
            return padre_id
        return db.scalar(select(m.modelo_padre.proyecto_id).where(m.modelo_padre.id == padre_id))

    def proyecto_del_item(request: Request, db: Session) -> int | None:
        if es_global:
            return proyecto_del_padre(request, db)
        item_id = _id(request, "item_id")
        if item_id is None:
            return None
        return db.scalar(select(modelo.proyecto_id).where(modelo.id == item_id))

    def buscar(db: Session, item_id: int) -> Any:
        registro = db.get(modelo, item_id)
        if registro is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe {m.etiqueta}")
        return registro

    def completar(valores: dict[str, Any], padre_id: int, ctx: ContextoAcceso) -> None:
        if m.campo_padre is not None:
            valores[m.campo_padre] = padre_id
        if "proyecto_id" in _columnas(modelo):
            valores["proyecto_id"] = ctx.proyecto_id

    @router.get(ruta_lista, response_model=list[Leer], tags=etiquetas)
    def listar(
        padre_id: int,
        ctx: Annotated[ContextoAcceso, Depends(requiere(m.modulo, "ver", proyecto_del_padre))],
        db: Db,
        incluir_inactivos: bool = False,
    ) -> Sequence[Any]:
        consulta = select(modelo)
        if m.campo_padre is not None:
            consulta = consulta.where(getattr(modelo, m.campo_padre) == padre_id)
        if not incluir_inactivos and "activo" in _columnas(modelo):
            consulta = consulta.where(modelo.activo.is_(True))
        return db.scalars(consulta.order_by(*[getattr(modelo, c) for c in m.orden])).all()

    @router.post(
        ruta_lista,
        response_model=Leer,
        status_code=status.HTTP_201_CREATED,
        tags=etiquetas,
    )
    def crear(
        padre_id: int,
        datos: Crear,
        ctx: Annotated[ContextoAcceso, Depends(requiere(m.modulo, "crear", proyecto_del_padre))],
        db: Db,
    ) -> Any:
        valores = datos.model_dump()
        completar(valores, padre_id, ctx)
        validar_referencias(db, m, valores, ctx.proyecto_id)
        validar_unico(db, m, valores, excluir=None)
        _validar_reglas(m, valores)
        registro = modelo(**valores)
        db.add(registro)
        db.flush()
        auditar(
            db, ctx.persona, modelo.__tablename__, registro.id, "crear", None, _a_json(m, registro)
        )
        db.commit()
        db.refresh(registro)
        return registro

    @router.get(ruta_item, response_model=Leer, tags=etiquetas)
    def ver(
        item_id: int,
        ctx: Annotated[ContextoAcceso, Depends(requiere(m.modulo, "ver", proyecto_del_item))],
        db: Db,
    ) -> Any:
        return buscar(db, item_id)

    @router.patch(ruta_item, response_model=Leer, tags=etiquetas)
    def editar(
        item_id: int,
        datos: Editar,
        ctx: Annotated[ContextoAcceso, Depends(requiere(m.modulo, "editar", proyecto_del_item))],
        db: Db,
    ) -> Any:
        registro = buscar(db, item_id)
        cambios = datos.model_dump(exclude_unset=True)
        obligatorios = {
            c.key
            for c in modelo.__table__.columns
            if not c.nullable and c.key in cambios and cambios[c.key] is None
        }
        if obligatorios:
            campo = sorted(obligatorios)[0]
            raise error_campo(422, campo, "Es obligatorio", "missing")
        antes = _a_json(m, registro)
        valores = {c: getattr(registro, c) for c in _columnas(modelo)} | cambios
        validar_referencias(db, m, valores, ctx.proyecto_id)
        validar_unico(db, m, valores, excluir=item_id)
        _validar_reglas(m, valores)
        for campo, valor in cambios.items():
            setattr(registro, campo, valor)
        db.flush()
        auditar(
            db, ctx.persona, modelo.__tablename__, item_id, "editar", antes, _a_json(m, registro)
        )
        db.commit()
        db.refresh(registro)
        return registro

    @router.delete(ruta_item, tags=etiquetas)
    def eliminar(
        item_id: int,
        ctx: Annotated[ContextoAcceso, Depends(requiere(m.modulo, "eliminar", proyecto_del_item))],
        db: Db,
    ) -> dict[str, str]:
        registro = buscar(db, item_id)
        antes = _a_json(m, registro)
        resultado = eliminar_o_desactivar(db, registro, m.etiqueta)
        despues = _a_json(m, registro) if resultado == "desactivado" else None
        auditar(db, ctx.persona, modelo.__tablename__, item_id, resultado, antes, despues)
        db.commit()
        return {"resultado": resultado}
