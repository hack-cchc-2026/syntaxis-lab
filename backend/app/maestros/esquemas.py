"""Esquemas de entrada y salida de los mantenedores (RF-MAN-01 a RF-MAN-10)."""

from datetime import date, time
from decimal import ROUND_HALF_UP, Decimal

from pydantic import BaseModel, ConfigDict, Field, computed_field

from app.maestros.tipos import Cantidad, Codigo, Monto, Numero, Porcentaje, Rut, texto
from app.models import Moneda, Periodicidad, Reajuste, TipoContrato, TipoEmpresa


class Leer(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int


# --- Empresa -------------------------------------------------------------------------------


class EmpresaCrear(BaseModel):
    rut: Rut
    razon_social: texto(160)
    tipo: TipoEmpresa


class EmpresaLeer(Leer):
    rut: str
    razon_social: str
    tipo: TipoEmpresa
    activo: bool


# --- Contrato ------------------------------------------------------------------------------


class ContratoCrear(BaseModel):
    codigo: texto(40)
    nombre: texto(200)
    tipo: TipoContrato
    mandante_id: int | None = None
    moneda: Moneda = Moneda.CLP
    retencion_pct: Porcentaje = Decimal(0)
    anticipo_pct: Porcentaje = Decimal(0)
    amortizacion_pct: Porcentaje = Decimal(0)
    reajuste: Reajuste = Reajuste.NINGUNO
    periodicidad: Periodicidad = Periodicidad.MENSUAL
    dia_corte: int = Field(default=25, ge=1, le=31)


class ContratoLeer(Leer):
    proyecto_id: int
    codigo: str
    nombre: str
    tipo: TipoContrato
    mandante_id: int | None
    moneda: Moneda
    retencion_pct: Numero
    anticipo_pct: Numero
    amortizacion_pct: Numero
    reajuste: Reajuste
    periodicidad: Periodicidad
    dia_corte: int
    activo: bool


# --- Partida -------------------------------------------------------------------------------


class PartidaCrear(BaseModel):
    codigo: Codigo
    descripcion: texto(240)
    unidad: texto(10)
    cantidad: Cantidad
    precio_unitario: Monto


class PartidaLeer(Leer):
    proyecto_id: int
    contrato_id: int
    codigo: str
    descripcion: str
    unidad: str
    cantidad: Numero
    precio_unitario: Numero
    activo: bool

    @computed_field  # type: ignore[prop-decorator]
    @property
    def total(self) -> float:
        """Cantidad de contrato por precio unitario, redondeado a 2 decimales."""
        total = (self.cantidad * self.precio_unitario).quantize(Decimal("0.01"), ROUND_HALF_UP)
        return float(total)


# --- Turno, cuadrilla y asignación ---------------------------------------------------------


class TurnoCrear(BaseModel):
    codigo: texto(10)
    nombre: texto(60)
    inicio: time
    fin: time


class TurnoLeer(Leer):
    proyecto_id: int
    codigo: str
    nombre: str
    inicio: time
    fin: time
    activo: bool


class CuadrillaCrear(BaseModel):
    codigo: Codigo
    nombre: texto(80)
    especialidad: texto(60)


class CuadrillaLeer(Leer):
    proyecto_id: int
    codigo: str
    nombre: str
    especialidad: str
    activo: bool


class AsignacionCrear(BaseModel):
    turno_id: int
    capataz_id: int | None = None
    dotacion: int = Field(default=0, ge=0, le=500)


class AsignacionLeer(Leer):
    cuadrilla_id: int
    turno_id: int
    capataz_id: int | None
    dotacion: int


# --- AWP -----------------------------------------------------------------------------------


class CwaCrear(BaseModel):
    codigo: Codigo
    nombre: texto(160)


class CwaLeer(Leer):
    proyecto_id: int
    codigo: str
    nombre: str
    activo: bool


class CwpCrear(CwaCrear):
    cwa_id: int


class CwpLeer(CwaLeer):
    cwa_id: int


class IwpCrear(BaseModel):
    codigo: Codigo
    nombre: texto(200)
    cwp_id: int
    partida_id: int | None = None
    cuadrilla_id: int | None = None
    cantidad: Cantidad | None = None


class IwpLeer(Leer):
    proyecto_id: int
    cwp_id: int
    partida_id: int | None
    cuadrilla_id: int | None
    codigo: str
    nombre: str
    cantidad: Numero | None
    activo: bool


# --- Catálogos -----------------------------------------------------------------------------


class CausaCrear(BaseModel):
    codigo: Codigo
    nombre: texto(80)


class CausaLeer(CausaCrear, Leer):
    proyecto_id: int
    activo: bool


class DiaNoLaborableCrear(BaseModel):
    fecha: date
    motivo: texto(120)


class DiaNoLaborableLeer(DiaNoLaborableCrear, Leer):
    proyecto_id: int


# --- Personas del proyecto ---------------------------------------------------------------


class PersonaDelProyecto(BaseModel):
    id: int
    nombre: str
    correo: str
    telefono: str | None
    activo: bool
    roles: list[str]


# --- Proyecto ------------------------------------------------------------------------------


class ProyectoEditar(BaseModel):
    nombre: texto(160) | None = None
    direccion: texto(240) | None = None
    inicio: date | None = None
    termino: date | None = None
    mandante_id: int | None = None


class ProyectoLeer(Leer):
    codigo: str
    nombre: str
    direccion: str | None
    inicio: date | None
    termino: date | None
    mandante_id: int | None
