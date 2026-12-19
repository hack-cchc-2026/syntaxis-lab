"""Base de medición y pago por partida (RF-BMP-01 a RF-BMP-05, tareas 1.4 y 1.5).

Cada guardado crea una versión nueva con fecha de vigencia; las anteriores no cambian.
El EDP usa `bmp_vigente(partida, fecha_de_corte)` y guarda el id de la versión usada, así
un cambio posterior no altera un EDP enviado.
"""

from datetime import date
from decimal import Decimal
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic_core import PydanticCustomError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.acceso import ContextoAcceso, requiere
from app.errores import numero_es
from app.maestros.crud import Db, auditar, error_campo
from app.maestros.tipos import Numero, Porcentaje, texto
from app.models import Bmp, Evidencia, Partida, PlantillaBmp, SubEtapa

router = APIRouter(tags=["bmp"])
CIEN = Decimal(100)


class SubEtapaDatos(BaseModel):
    nombre: texto(120)
    criterio: str | None = None
    pct_fisico: Porcentaje
    pct_pago: Porcentaje
    evidencia: list[Evidencia] = Field(default_factory=list)
    evidencia_detalle: texto(200) | None = None
    documento_exigido: texto(160) | None = None
    # Lo que se paga de esta sub-etapa mientras falta el documento; sin documento exigido
    # no aplica, y con documento sin este valor se paga 0 %.
    pct_pago_sin_documento: Porcentaje | None = None

    @model_validator(mode="after")
    def _sin_documento(self) -> "SubEtapaDatos":
        if self.documento_exigido is None:
            self.pct_pago_sin_documento = None
        elif self.pct_pago_sin_documento is None:
            self.pct_pago_sin_documento = Decimal(0)
        return self


class BmpGuardar(BaseModel):
    criterio_medicion: texto(2000)
    unidad: texto(10)
    vigente_desde: date | None = None
    sub_etapas: list[SubEtapaDatos] = Field(min_length=1)

    @field_validator("sub_etapas")
    @classmethod
    def _pago_suma_cien(cls, sub_etapas: list[SubEtapaDatos]) -> list[SubEtapaDatos]:
        suma = sum((s.pct_pago for s in sub_etapas), Decimal(0))
        if suma != CIEN:
            diferencia = CIEN - suma
            detalle = (
                f"faltan {numero_es(diferencia)} % para 100 %"
                if diferencia > 0
                else f"sobran {numero_es(-diferencia)} %"
            )
            raise PydanticCustomError(
                "suma_pago",
                f"Los % de pago suman {numero_es(suma)} %; {detalle}.",
            )
        return sub_etapas


class SubEtapaLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    orden: int
    nombre: str
    criterio: str | None
    pct_fisico: Numero
    pct_pago: Numero
    evidencia: list[Evidencia]
    evidencia_detalle: str | None
    documento_exigido: str | None
    pct_pago_sin_documento: Numero | None


class BmpLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    partida_id: int
    version: int
    vigente_desde: date
    criterio_medicion: str
    unidad: str
    plantilla_id: int | None
    creado_por_id: int | None
    sub_etapas: list[SubEtapaLeer]


class PlantillaLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo: str
    nombre: str
    unidad: str
    criterio_medicion: str
    sub_etapas: list[dict[str, Any]]


class PartidaConBmp(BaseModel):
    """Partida del proyecto y su última versión de BMP (sin precios)."""

    partida_id: int
    contrato_id: int
    codigo: str
    descripcion: str
    unidad: str
    activo: bool
    version: int | None
    vigente_desde: date | None
    sub_etapas: int


class AplicarPlantilla(BaseModel):
    plantilla_id: int
    vigente_desde: date | None = None


# --- Servicio ------------------------------------------------------------------------------


def ultima_version(db: Session, partida_id: int) -> Bmp | None:
    return db.scalar(
        select(Bmp).where(Bmp.partida_id == partida_id).order_by(Bmp.version.desc()).limit(1)
    )


def bmp_vigente(db: Session, partida_id: int, fecha: date) -> Bmp | None:
    """Versión que rige en `fecha`: la de mayor vigencia que no la supera."""
    return db.scalar(
        select(Bmp)
        .where(Bmp.partida_id == partida_id, Bmp.vigente_desde <= fecha)
        .order_by(Bmp.vigente_desde.desc(), Bmp.version.desc())
        .limit(1)
    )


def guardar_version(
    db: Session,
    partida: Partida,
    datos: BmpGuardar,
    persona_id: int | None,
    plantilla_id: int | None = None,
) -> Bmp:
    anterior = ultima_version(db, partida.id)
    vigente_desde = datos.vigente_desde or date.today()
    if anterior is not None and vigente_desde < anterior.vigente_desde:
        raise error_campo(
            422,
            "vigente_desde",
            f"Debe ser igual o posterior al {anterior.vigente_desde:%d-%m-%Y}, "
            f"inicio de la versión {anterior.version}",
            "regla",
        )
    version = (
        db.scalar(select(func.max(Bmp.version)).where(Bmp.partida_id == partida.id)) or 0
    ) + 1
    bmp = Bmp(
        proyecto_id=partida.proyecto_id,
        partida_id=partida.id,
        version=version,
        vigente_desde=vigente_desde,
        criterio_medicion=datos.criterio_medicion,
        unidad=datos.unidad,
        plantilla_id=plantilla_id,
        creado_por_id=persona_id,
    )
    bmp.sub_etapas = [
        SubEtapa(
            orden=i,
            **(s.model_dump(exclude={"evidencia"}) | {"evidencia": [v.value for v in s.evidencia]}),
        )
        for i, s in enumerate(datos.sub_etapas, start=1)
    ]
    db.add(bmp)
    db.flush()
    return bmp


def datos_de_plantilla(
    plantilla: PlantillaBmp, partida: Partida, vigente_desde: date | None
) -> BmpGuardar:
    """Copia independiente de la plantilla: editar la plantilla después no la cambia."""
    return BmpGuardar.model_validate(
        {
            "criterio_medicion": plantilla.criterio_medicion,
            "unidad": partida.unidad,
            "vigente_desde": vigente_desde,
            "sub_etapas": [dict(s) for s in plantilla.sub_etapas],
        }
    )


# --- Rutas ---------------------------------------------------------------------------------


def _proyecto_de_la_partida(request: Request, db: Session) -> int | None:
    try:
        partida_id = int(request.path_params["partida_id"])
    except (KeyError, ValueError):
        return None
    return db.scalar(select(Partida.proyecto_id).where(Partida.id == partida_id))


def _puede(accion: str) -> Any:
    return Depends(requiere("bmp", accion, _proyecto_de_la_partida))


def _registrar_version(db: Session, ctx: ContextoAcceso, partida: Partida, bmp: Bmp) -> Bmp:
    despues = BmpLeer.model_validate(bmp).model_dump(mode="json")
    auditar(db, ctx.persona, "bmp", bmp.id, f"version_{bmp.version}", None, despues)
    db.commit()
    db.refresh(bmp)
    return bmp


@router.get("/partidas/{partida_id}/bmp", response_model=BmpLeer | None)
def ver_bmp(partida_id: int, _ctx: Annotated[ContextoAcceso, _puede("ver")], db: Db) -> Bmp | None:
    """Última versión de la BMP de la partida (null si aún no tiene)."""
    return ultima_version(db, partida_id)


@router.get("/partidas/{partida_id}/bmp/versiones", response_model=list[BmpLeer])
def versiones_bmp(
    partida_id: int, _ctx: Annotated[ContextoAcceso, _puede("ver")], db: Db
) -> list[Bmp]:
    consulta = select(Bmp).where(Bmp.partida_id == partida_id).order_by(Bmp.version.desc())
    return list(db.scalars(consulta).all())


@router.put("/partidas/{partida_id}/bmp", response_model=BmpLeer)
def guardar_bmp(
    partida_id: int,
    datos: BmpGuardar,
    ctx: Annotated[ContextoAcceso, _puede("editar")],
    db: Db,
) -> Bmp:
    """Guarda una versión nueva; la anterior queda igual para los EDP que la usaron."""
    partida = db.get(Partida, partida_id)
    assert partida is not None  # el permiso ya resolvió la partida
    bmp = guardar_version(db, partida, datos, ctx.persona.id)
    return _registrar_version(db, ctx, partida, bmp)


@router.post("/partidas/{partida_id}/bmp/plantilla", response_model=BmpLeer)
def aplicar_plantilla(
    partida_id: int,
    datos: AplicarPlantilla,
    ctx: Annotated[ContextoAcceso, _puede("editar")],
    db: Db,
) -> Bmp:
    partida = db.get(Partida, partida_id)
    assert partida is not None
    plantilla = db.get(PlantillaBmp, datos.plantilla_id)
    if plantilla is None or not plantilla.activo:
        raise error_campo(422, "plantilla_id", "No existe la plantilla", "referencia")
    copia = datos_de_plantilla(plantilla, partida, datos.vigente_desde)
    bmp = guardar_version(db, partida, copia, ctx.persona.id, plantilla_id=plantilla.id)
    return _registrar_version(db, ctx, partida, bmp)


@router.get("/proyectos/{proyecto_id}/plantillas-bmp", response_model=list[PlantillaLeer])
def listar_plantillas(
    proyecto_id: int,
    _ctx: Annotated[ContextoAcceso, Depends(requiere("bmp", "ver"))],
    db: Db,
) -> list[PlantillaBmp]:
    consulta = select(PlantillaBmp).where(PlantillaBmp.activo.is_(True))
    return list(db.scalars(consulta.order_by(PlantillaBmp.nombre)).all())


@router.get("/proyectos/{proyecto_id}/bmp", response_model=list[PartidaConBmp])
def resumen_bmp(
    proyecto_id: int,
    _ctx: Annotated[ContextoAcceso, Depends(requiere("bmp", "ver"))],
    db: Db,
) -> list[PartidaConBmp]:
    """Partidas del proyecto con el estado de su BMP, para elegir cuál ver o editar."""
    partidas = db.scalars(
        select(Partida)
        .where(Partida.proyecto_id == proyecto_id)
        .order_by(Partida.contrato_id, Partida.codigo)
    ).all()
    resumen = []
    for partida in partidas:
        ultima = ultima_version(db, partida.id)
        resumen.append(
            PartidaConBmp(
                partida_id=partida.id,
                contrato_id=partida.contrato_id,
                codigo=partida.codigo,
                descripcion=partida.descripcion,
                unidad=partida.unidad,
                activo=partida.activo,
                version=ultima.version if ultima else None,
                vigente_desde=ultima.vigente_desde if ultima else None,
                sub_etapas=len(ultima.sub_etapas) if ultima else 0,
            )
        )
    return resumen
