"""API del estado de pago: armar al corte, ver y enviar (add-edp-review 1.3).

Permisos (app/matriz.py): armar es editar en `edp`, ver es ver en `edp` y enviar es aprobar en
`revision_edp`. El capataz no tiene ninguno: nunca ve el EDP ni sus montos (RF-ROL-07). La
decisión sobre el EDP enviado (aprobar en `edp`) es solo del rol mandante, sobre los contratos de
su empresa (add-edp-review 3.3, RF-EDP-06).
"""

from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.acceso import ContextoAcceso, requiere
from app.db import get_db
from app.edp.armado import (
    ErrorArmado,
    armar_edp,
    crear_revision,
    decidir_linea,
    enviar_edp,
    validar_en_lote,
)
from app.edp.mandante import aprobar_edp, decidir_partida, devolver_edp
from app.edp.pdf import PdfNoDisponible, generar_pdf
from app.maestros.crud import auditar
from app.maestros.tipos import Numero
from app.models import Accion, Contrato, DecisionMandante, Edp, EdpLinea, EstadoEdp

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


class EdpDelProyecto(EdpResumen):
    contrato_codigo: str
    contrato_nombre: str
    por_revisar: int


class ArmarEdp(BaseModel):
    corte: date


class DecisionLinea(BaseModel):
    accion: Literal["validar", "validar_parcial", "pedir_respaldo", "observar"]
    porcentaje: Decimal | None = Field(default=None, gt=0, lt=100)
    comentario: str | None = Field(default=None, max_length=500)


class DecisionDelMandante(BaseModel):
    decision: DecisionMandante
    comentario: str | None = Field(default=None, max_length=500)


class ResultadoLote(BaseModel):
    validados: int
    edp: EdpLeer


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


def _solo_mandante(ctx: ContextoAcceso) -> bool:
    return ctx.roles == ["mandante"]


def _visible(ctx: ContextoAcceso, contrato: Contrato, edp: Edp | None = None) -> bool:
    """El mandante solo ve los EDP de los contratos de su empresa (RF-ROL-05) y recién desde que
    se le envían: el borrador en revisión es de oficina técnica."""
    if not _solo_mandante(ctx):
        return True
    empresa = ctx.persona.empresa_id
    if empresa is None or contrato.mandante_id != empresa:
        return False
    return edp is None or edp.estado != EstadoEdp.EN_REVISION


# Lo que el mandante no ve del detalle: el trabajo interno de oficina técnica (estado y
# confianza del avance, explicación del agente, comentarios) y los reportes del capataz.
CAMPOS_INTERNOS = (
    "avance_id",
    "estado",
    "confianza",
    "explicacion",
    "comentario",
    "reporte_id",
    "fotos",
)


def _para_mandante(edp: Edp) -> dict[str, Any]:
    datos = EdpLeer.model_validate(edp).model_dump(mode="json")
    for linea in datos["lineas"]:
        linea["motivo_revision"] = None
        linea["requiere_revision"] = False
        for detalle in linea["detalle"]:
            for campo in CAMPOS_INTERNOS:
                detalle.pop(campo, None)
    return datos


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
    ctx: Annotated[ContextoAcceso, Depends(requiere("edp", Accion.VER, _proyecto_del_contrato))],
) -> list[Edp]:
    contrato = db.get(Contrato, contrato_id)
    if contrato is None or not _visible(ctx, contrato):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No existe")
    consulta = (
        select(Edp)
        .where(Edp.contrato_id == contrato_id)
        .order_by(Edp.numero.desc(), Edp.revision.desc())
    )
    if _solo_mandante(ctx):
        consulta = consulta.where(Edp.estado != EstadoEdp.EN_REVISION)
    return list(db.scalars(consulta))


@router.get("/proyectos/{proyecto_id}/edp", response_model=list[EdpDelProyecto])
def listar_del_proyecto(
    proyecto_id: int,
    db: Db,
    ctx: Annotated[ContextoAcceso, Depends(requiere("edp", Accion.VER))],
) -> list[dict[str, Any]]:
    """EDP del proyecto, del más reciente al más antiguo, con cuántas partidas piden revisión."""
    consulta = (
        select(Edp, Contrato.codigo, Contrato.nombre)
        .join(Contrato, Contrato.id == Edp.contrato_id)
        .where(Edp.proyecto_id == proyecto_id)
        .order_by(Edp.corte.desc(), Edp.numero.desc(), Edp.revision.desc())
    )
    if _solo_mandante(ctx):
        consulta = consulta.where(
            Contrato.mandante_id == ctx.persona.empresa_id, Edp.estado != EstadoEdp.EN_REVISION
        )
    filas = db.execute(consulta)
    return [
        _resumen(edp)
        | {
            "contrato_codigo": codigo,
            "contrato_nombre": nombre,
            "por_revisar": sum(1 for linea in edp.lineas if linea.requiere_revision),
        }
        for edp, codigo, nombre in filas
    ]


@router.get("/edp/{edp_id}", response_model=EdpLeer)
def ver(
    edp_id: int,
    db: Db,
    ctx: Annotated[ContextoAcceso, Depends(requiere("edp", Accion.VER, _proyecto_del_edp))],
) -> Edp | dict[str, Any]:
    edp = db.get(Edp, edp_id)
    contrato = db.get(Contrato, edp.contrato_id) if edp else None
    if edp is None or contrato is None or not _visible(ctx, contrato, edp):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No existe")
    return _para_mandante(edp) if _solo_mandante(ctx) else edp


@router.get(
    "/edp/{edp_id}/pdf",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
)
def pdf(
    edp_id: int,
    db: Db,
    ctx: Annotated[ContextoAcceso, Depends(requiere("edp", Accion.VER, _proyecto_del_edp))],
) -> Response:
    """PDF con resumen, detalle por partida y anexo fotográfico (RF-EDP-04). Mismas reglas que
    ver el EDP: el mandante solo el de su contrato y ya enviado; el capataz nunca."""
    edp = db.get(Edp, edp_id)
    contrato = db.get(Contrato, edp.contrato_id) if edp else None
    if edp is None or contrato is None or not _visible(ctx, contrato, edp):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No existe")
    nombre = f"EDP-{edp.numero}{f'-rev{edp.revision}' if edp.revision else ''}-{contrato.codigo}"
    try:
        pdf = generar_pdf(db, edp)
    except PdfNoDisponible as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error)) from error
    return Response(
        pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{_seguro(nombre)}.pdf"',
            "Cache-Control": "private, no-store",
        },
    )


def _seguro(nombre: str) -> str:
    return "".join(c if c.isalnum() or c in "-_" else "-" for c in nombre)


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


def _edp_en_proceso(db: Session, edp_id: int) -> Edp:
    edp = db.get(Edp, edp_id)
    if edp is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No existe")
    return edp


@router.post("/edp/{edp_id}/lineas/{linea_id}/decision", response_model=EdpLeer)
def decidir(
    edp_id: int,
    linea_id: int,
    datos: DecisionLinea,
    db: Db,
    ctx: Annotated[
        ContextoAcceso, Depends(requiere("revision_edp", Accion.EDITAR, _proyecto_del_edp))
    ],
) -> Edp:
    """Validar, validar parcial, pedir respaldo u observar una partida (RF-EDP-03)."""
    edp = _edp_en_proceso(db, edp_id)
    linea = db.get(EdpLinea, linea_id)
    if linea is None or linea.edp_id != edp.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No existe")
    codigo = linea.codigo
    try:
        edp = decidir_linea(
            db, edp, linea, datos.accion, ctx.persona.id, datos.porcentaje, datos.comentario
        )
    except ErrorArmado as error:
        db.rollback()
        raise _conflicto(error) from error
    auditar(
        db,
        ctx.persona,
        "edp",
        edp.id,
        datos.accion,
        None,
        {"partida": codigo} | datos.model_dump(mode="json"),
    )
    db.commit()
    db.refresh(edp)
    return edp


@router.post("/edp/{edp_id}/validar-lote", response_model=ResultadoLote)
def validar_lote(
    edp_id: int,
    db: Db,
    ctx: Annotated[
        ContextoAcceso, Depends(requiere("revision_edp", Accion.EDITAR, _proyecto_del_edp))
    ],
) -> dict[str, Any]:
    """Valida de una vez los avances sobre el umbral de las partidas que no piden revisión."""
    edp = _edp_en_proceso(db, edp_id)
    try:
        validados = validar_en_lote(db, edp, ctx.persona.id)
    except ErrorArmado as error:
        db.rollback()
        raise _conflicto(error) from error
    auditar(db, ctx.persona, "edp", edp.id, "validar_lote", None, {"validados": validados})
    db.commit()
    db.refresh(edp)
    return {"validados": validados, "edp": edp}


def _del_mandante(db: Session, ctx: ContextoAcceso, edp_id: int) -> Edp:
    """EDP de un contrato de la empresa de quien decide; solo el mandante decide por el mandante."""
    edp = db.get(Edp, edp_id)
    contrato = db.get(Contrato, edp.contrato_id) if edp else None
    if edp is None or contrato is None or not _visible(ctx, contrato, edp):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No existe")
    if not _solo_mandante(ctx):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo el mandante decide sobre el EDP.")
    return edp


Mandante = Annotated[ContextoAcceso, Depends(requiere("edp", Accion.APROBAR, _proyecto_del_edp))]


@router.post("/edp/{edp_id}/lineas/{linea_id}/mandante", response_model=EdpLeer)
def decidir_como_mandante(
    edp_id: int, linea_id: int, datos: DecisionDelMandante, db: Db, ctx: Mandante
) -> dict[str, Any]:
    """Aprobar, observar, pedir respaldo o rechazar una partida del EDP enviado."""
    edp = _del_mandante(db, ctx, edp_id)
    linea = db.get(EdpLinea, linea_id)
    if linea is None or linea.edp_id != edp.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No existe")
    try:
        decidir_partida(db, edp, linea, datos.decision, datos.comentario)
    except ErrorArmado as error:
        db.rollback()
        raise _conflicto(error) from error
    auditar(
        db,
        ctx.persona,
        "edp",
        edp.id,
        "decision_mandante",
        None,
        {"partida": linea.codigo} | datos.model_dump(mode="json"),
    )
    db.commit()
    db.refresh(edp)
    return _para_mandante(edp)


@router.post("/edp/{edp_id}/aprobar", response_model=EdpLeer)
def aprobar(edp_id: int, db: Db, ctx: Mandante) -> dict[str, Any]:
    """El mandante aprueba el EDP completo."""
    return _cerrar_como_mandante(db, ctx, edp_id, aprobar_edp, "aprobar")


@router.post("/edp/{edp_id}/devolver", response_model=EdpLeer)
def devolver(edp_id: int, db: Db, ctx: Mandante) -> dict[str, Any]:
    """El mandante devuelve el EDP a oficina técnica con sus observaciones."""
    return _cerrar_como_mandante(db, ctx, edp_id, devolver_edp, "devolver")


def _cerrar_como_mandante(
    db: Session,
    ctx: ContextoAcceso,
    edp_id: int,
    accion: Callable[[Session, Edp], Edp],
    nombre: str,
) -> dict[str, Any]:
    edp = _del_mandante(db, ctx, edp_id)
    antes = _resumen(edp)
    try:
        accion(db, edp)
    except ErrorArmado as error:
        db.rollback()
        raise _conflicto(error) from error
    auditar(db, ctx.persona, "edp", edp.id, nombre, antes, _resumen(edp))
    db.commit()
    db.refresh(edp)
    return _para_mandante(edp)


@router.post("/edp/{edp_id}/revision", response_model=EdpLeer, status_code=201)
def revisar_observado(
    edp_id: int,
    db: Db,
    ctx: Annotated[
        ContextoAcceso, Depends(requiere("revision_edp", Accion.EDITAR, _proyecto_del_edp))
    ],
) -> Edp:
    """Oficina técnica crea la revisión del EDP que el mandante devolvió (RF-EDP-05)."""
    edp = _edp_en_proceso(db, edp_id)
    try:
        nueva = crear_revision(db, edp, ctx.persona.id)
    except ErrorArmado as error:
        db.rollback()
        raise _conflicto(error) from error
    auditar(db, ctx.persona, "edp", nueva.id, "crear_revision", _resumen(edp), _resumen(nueva))
    db.commit()
    db.refresh(nueva)
    return nueva
