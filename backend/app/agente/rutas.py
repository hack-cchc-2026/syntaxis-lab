"""API del reporte de terreno (add-edp-review 2.1 y 2.3).

- `POST /proyectos/{id}/reportes`: el capataz envía texto y fotos; `id_cliente` hace idempotente
  el reintento sin conexión.
- `GET /reportes/{id}/eventos`: SSE con los pasos del agente y su resultado.
- `GET /proyectos/{id}/hoy`: cuadrilla, turno, tareas con avance físico y reportes del día.

Al capataz nunca le llegan montos, precios ni % de pago (RF-ROL-07, RF-MOV-11).
"""

import json
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.acceso import ContextoAcceso, requiere
from app.agente import cola
from app.agente.contexto import armar_contexto
from app.agente.servicio import TIPOS_IMAGEN, para_capataz
from app.config import get_settings
from app.db import AbrirSesion, get_abrir_sesion, get_db
from app.models import Accion, Adjunto, Reporte, TipoAdjunto

router = APIRouter(tags=["reportes"])
Db = Annotated[Session, Depends(get_db)]

MAX_FOTOS = 4
MAX_BYTES = 5 * 1024 * 1024
EXTENSION = {v: k for k, v in TIPOS_IMAGEN.items()}


class AdjuntoLeer(BaseModel):
    id: int
    tipo: str
    nombre: str | None


class ReporteLeer(BaseModel):
    id: int
    estado: str
    texto: str | None
    respuesta: str | None
    recibido_en: datetime
    resultado: dict[str, Any] | None
    adjuntos: list[AdjuntoLeer]


def _leer(reporte: Reporte) -> ReporteLeer:
    return ReporteLeer(
        id=reporte.id,
        estado=reporte.estado,
        texto=reporte.texto,
        respuesta=reporte.respuesta,
        recibido_en=reporte.recibido_en,
        resultado=para_capataz(reporte.resultado),
        adjuntos=[AdjuntoLeer(id=a.id, tipo=a.tipo, nombre=a.nombre) for a in reporte.adjuntos],
    )


def _proyecto_del_reporte(request: Request, db: Session) -> int | None:
    try:
        reporte_id = int(request.path_params["reporte_id"])
    except (KeyError, ValueError):
        return None
    return db.scalar(select(Reporte.proyecto_id).where(Reporte.id == reporte_id))


def _proyecto_del_adjunto(request: Request, db: Session) -> int | None:
    try:
        adjunto_id = int(request.path_params["adjunto_id"])
    except (KeyError, ValueError):
        return None
    return db.scalar(
        select(Reporte.proyecto_id)
        .join(Adjunto, Adjunto.reporte_id == Reporte.id)
        .where(Adjunto.id == adjunto_id)
    )


def _puede_ver(ctx: ContextoAcceso, reporte: Reporte) -> bool:
    """El capataz ve solo sus reportes; oficina técnica y el resto con permiso, todos."""
    return ctx.roles != ["capataz"] or reporte.persona_id == ctx.persona.id


def _error(campo: str, mensaje: str) -> HTTPException:
    return HTTPException(
        status.HTTP_422_UNPROCESSABLE_CONTENT, [{"campo": campo, "mensaje": mensaje}]
    )


@router.post(
    "/proyectos/{proyecto_id}/reportes",
    response_model=ReporteLeer,
    status_code=status.HTTP_201_CREATED,
)
async def crear_reporte(
    proyecto_id: int,
    db: Db,
    tareas: BackgroundTasks,
    abrir: Annotated[AbrirSesion, Depends(get_abrir_sesion)],
    ctx: Annotated[ContextoAcceso, Depends(requiere("reportes", Accion.CREAR))],
    id_cliente: Annotated[str, Form(min_length=1, max_length=64)],
    texto: Annotated[str | None, Form(max_length=2000)] = None,
    fotos: Annotated[list[UploadFile] | None, File()] = None,
) -> ReporteLeer:
    existente = db.scalar(
        select(Reporte).where(
            Reporte.persona_id == ctx.persona.id, Reporte.id_cliente == id_cliente
        )
    )
    if existente is not None:
        return _leer(existente)

    fotos = fotos or []
    texto = (texto or "").strip() or None
    if not texto and not fotos:
        raise _error("texto", "Escribe qué avanzaron o adjunta una foto.")
    if len(fotos) > MAX_FOTOS:
        raise _error("fotos", f"Puedes enviar hasta {MAX_FOTOS} fotos por reporte.")
    contenidos = []
    for foto in fotos:
        if foto.content_type not in EXTENSION:
            raise _error("fotos", "Las fotos deben ser JPG, PNG, WebP o GIF.")
        datos = await foto.read()
        if len(datos) > MAX_BYTES:
            raise _error("fotos", "Cada foto puede pesar hasta 5 MB.")
        contenidos.append((foto, datos))

    reporte = Reporte(
        proyecto_id=proyecto_id,
        persona_id=ctx.persona.id,
        id_cliente=id_cliente,
        canal="app",
        texto=texto,
        recibido_en=datetime.now(UTC),
    )
    db.add(reporte)
    db.flush()
    base = Path(get_settings().evidencia_dir)
    for foto, datos in contenidos:
        relativa = (
            Path(str(proyecto_id))
            / str(reporte.id)
            / (uuid.uuid4().hex + EXTENSION[foto.content_type or ""])
        )
        destino = base / relativa
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(datos)
        reporte.adjuntos.append(
            Adjunto(tipo=TipoAdjunto.FOTO, ruta=relativa.as_posix(), nombre=foto.filename)
        )
    db.commit()
    db.refresh(reporte)
    # Rito trabaja apenas llega el reporte, aunque después se corte la señal del capataz.
    ejecucion = cola.registrar(reporte.id)
    if ejecucion is not None:
        tareas.add_task(cola.ejecutar, reporte.id, ejecucion, abrir)
    return _leer(reporte)


def _sse(eventos: Iterator[dict[str, Any]]) -> Iterator[str]:
    for evento in eventos:
        tipo = evento.pop("tipo")
        yield f"event: {tipo}\ndata: {json.dumps(evento, ensure_ascii=False)}\n\n"


@router.get("/reportes/{reporte_id}/eventos")
def eventos(
    reporte_id: int,
    db: Db,
    abrir: Annotated[AbrirSesion, Depends(get_abrir_sesion)],
    ctx: Annotated[
        ContextoAcceso, Depends(requiere("reportes", Accion.VER, _proyecto_del_reporte))
    ],
) -> StreamingResponse:
    """Pasos y resultado del agente; si el reporte quedó sin procesar, lo procesa."""
    reporte = db.get(Reporte, reporte_id)
    if reporte is None or not _puede_ver(ctx, reporte):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No existe")
    return StreamingResponse(
        _sse(cola.seguir(reporte_id, abrir)),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/proyectos/{proyecto_id}/hoy")
def hoy(
    proyecto_id: int,
    db: Db,
    ctx: Annotated[ContextoAcceso, Depends(requiere("reportes", Accion.VER))],
) -> dict[str, Any]:
    """Lo que el capataz necesita para informar: su cuadrilla, turno, tareas y reportes."""
    contexto = armar_contexto(db, proyecto_id, ctx.persona, datetime.now(UTC))
    reportes = db.scalars(
        select(Reporte)
        .where(Reporte.proyecto_id == proyecto_id, Reporte.persona_id == ctx.persona.id)
        .order_by(Reporte.recibido_en.desc(), Reporte.id.desc())
        .limit(20)
    )
    return {
        "fecha": contexto.fecha.isoformat(),
        "cuadrilla": contexto.cuadrilla,
        "turno": contexto.turno,
        "tareas": [
            {
                "iwp": t.codigo,
                "nombre": t.nombre,
                "unidad": t.unidad,
                "cantidad": float(t.cantidad) if t.cantidad is not None else None,
                "sub_etapas": [
                    {
                        "orden": s.orden,
                        "nombre": s.nombre,
                        "avance": float(s.avance),
                        "en_revision": s.en_revision,
                    }
                    for s in t.sub_etapas
                ],
            }
            for t in contexto.tareas
        ],
        "reportes": [_leer(r).model_dump(mode="json") for r in reversed(list(reportes))],
    }


@router.get("/evidencia/{adjunto_id}")
def evidencia(
    adjunto_id: int,
    db: Db,
    ctx: Annotated[
        ContextoAcceso, Depends(requiere("reportes", Accion.VER, _proyecto_del_adjunto))
    ],
) -> FileResponse:
    adjunto = db.get(Adjunto, adjunto_id)
    reporte = db.get(Reporte, adjunto.reporte_id) if adjunto else None
    if adjunto is None or reporte is None or not _puede_ver(ctx, reporte):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No existe")
    ruta = Path(get_settings().evidencia_dir) / adjunto.ruta
    if not ruta.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No existe")
    return FileResponse(ruta, headers={"Cache-Control": "private, max-age=3600"})
