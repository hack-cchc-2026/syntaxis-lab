"""API del estado de pago: armar al corte, ver y enviar (add-edp-review 1.3).

Permisos (app/matriz.py): armar es editar en `edp`, ver es ver en `edp` y enviar es aprobar en
`revision_edp`. El capataz no tiene ninguno: nunca ve el EDP ni sus montos (RF-ROL-07).
"""

from datetime import date, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.acceso import ContextoAcceso, requiere
from app.db import get_db
from app.edp.armado import ErrorArmado, armar_edp, enviar_edp
from app.maestros.crud import auditar
from app.maestros.tipos import Numero
from app.models import Accion, Contrato, Edp

router = APIRouter(tags=["edp"])
Db = Annotated[Session, Depends(get_db)]


class EdpLineaLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    partida_id: int
    bmp_id: int | None
    codigo: str
    descripcion: str
    unidad: str
    precio_unitario: Numero
    cantidad_contrato: Numero
    cantidad_anterior: Numero
    cantidad_periodo: Numero
    cantidad_acumulada: Numero
    monto_anterior: Numero
    monto_periodo: Numero
    monto_acumulado: Numero
    pct_acumulado: Numero
    pendiente_documento: Numero
    sobre_contrato: bool
    detalle: list[dict[str, Any]]
    requiere_revision: bool
    motivo_revision: str | None
    decision_mandante: str
    comentario_mandante: str | None


class EdpResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    contrato_id: int
    numero: int
    revision: int
    periodo_desde: date | None
    corte: date
    estado: str
    moneda: str
    uf_base: Numero | None
    uf_corte: Numero | None
    bruto: Numero
    reajuste: Numero
    retencion: Numero
    amortizacion: Numero
    descuentos: Numero
    neto: Numero
    neto_clp: Numero | None
    armado_en: datetime
    enviado_en: datetime | None


class EdpLeer(EdpResumen):
    lineas: list[EdpLineaLeer]


class ArmarEdp(BaseModel):
    corte: date


def _proyecto_del_contrato(request: Request, db: Session) -> int | None:
    try:
        contrato_id = int(request.path_params["contrato_id"])
    except (KeyError, ValueError):
        return None
    return db.scalar(select(Contrato.proyecto_id).where(Contrato.id == contrato_id))


def _proyecto_del_edp(request: Request, db: Session) -> int | None:
    try:
        edp_id = int(request.path_params["edp_id"])
    except (KeyError, ValueError):
        return None
    return db.scalar(select(Edp.proyecto_id).where(Edp.id == edp_id))


def _conflicto(error: ErrorArmado) -> HTTPException:
    return HTTPException(
        status.HTTP_409_CONFLICT,
        {"codigo": "edp", "campo": error.campo, "mensaje": error.mensaje},
    )


def _resumen(edp: Edp) -> dict[str, Any]:
    return EdpResumen.model_validate(edp).model_dump(mode="json")


@router.post(
    "/contratos/{contrato_id}/edp", response_model=EdpLeer, status_code=status.HTTP_201_CREATED
)
def armar(
    contrato_id: int,
    datos: ArmarEdp,
    db: Db,
    ctx: Annotated[ContextoAcceso, Depends(requiere("edp", Accion.EDITAR, _proyecto_del_contrato))],
) -> Edp:
    """Arma el EDP al corte; si el último sigue en revisión, lo vuelve a armar con datos al día."""
    contrato = db.get(Contrato, contrato_id)
    if contrato is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No existe")
    try:
        edp = armar_edp(db, contrato, datos.corte)
    except ErrorArmado as error:
        db.rollback()
        raise _conflicto(error) from error
    auditar(db, ctx.persona, "edp", edp.id, "armar", None, _resumen(edp))
    db.commit()
    db.refresh(edp)
    return edp


@router.get("/contratos/{contrato_id}/edp", response_model=list[EdpResumen])
def listar(
    contrato_id: int,
    db: Db,
    _ctx: Annotated[ContextoAcceso, Depends(requiere("edp", Accion.VER, _proyecto_del_contrato))],
) -> list[Edp]:
    return list(
        db.scalars(
            select(Edp)
            .where(Edp.contrato_id == contrato_id)
            .order_by(Edp.numero.desc(), Edp.revision.desc())
        )
    )


@router.get("/edp/{edp_id}", response_model=EdpLeer)
def ver(
    edp_id: int,
    db: Db,
    _ctx: Annotated[ContextoAcceso, Depends(requiere("edp", Accion.VER, _proyecto_del_edp))],
) -> Edp:
    edp = db.get(Edp, edp_id)
    if edp is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No existe")
    return edp


@router.post("/edp/{edp_id}/enviar", response_model=EdpLeer)
def enviar(
    edp_id: int,
    db: Db,
    ctx: Annotated[
        ContextoAcceso, Depends(requiere("revision_edp", Accion.APROBAR, _proyecto_del_edp))
    ],
) -> Edp:
    edp = db.get(Edp, edp_id)
    if edp is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No existe")
    antes = _resumen(edp)
    try:
        enviar_edp(db, edp, ctx.persona.id)
    except ErrorArmado as error:
        db.rollback()
        raise _conflicto(error) from error
    auditar(db, ctx.persona, "edp", edp.id, "enviar", antes, _resumen(edp))
    db.commit()
    db.refresh(edp)
    return edp
