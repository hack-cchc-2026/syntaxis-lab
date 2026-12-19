"""Modelos de la base de datos.

Acceso (change add-auth-roles): persona, rol, permiso, perfil, proyecto, invitación y
auditoría. Datos maestros (change add-master-data): empresa, contrato, partida, turno,
cuadrilla, AWP (CWA, CWP, IWP), catálogos y BMP versionada. Estado de pago (change
add-edp-review): UF, reportes de terreno con evidencia, avances propuestos, EDP y sus líneas.
Ver docs/SRS.md sección 5.
"""

import uuid
from datetime import date, datetime, time
from decimal import Decimal
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    Time,
    UniqueConstraint,
    Uuid,
    func,
    true,
)
from sqlalchemy import false as sql_false
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

JSONVariant = JSON().with_variant(JSONB(), "postgresql")


class Accion(StrEnum):
    """Acciones de la matriz de permisos (RF-ROL-02)."""

    VER = "ver"
    CREAR = "crear"
    EDITAR = "editar"
    APROBAR = "aprobar"
    ELIMINAR = "eliminar"


ACCIONES_SQL = ", ".join(f"'{a.value}'" for a in Accion)


class Persona(Base):
    __tablename__ = "persona"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))
    correo: Mapped[str] = mapped_column(String(254), unique=True)
    telefono: Mapped[str | None] = mapped_column(String(20))
    # Empresa a la que pertenece; para el mandante define qué contratos ve (RF-ROL-05).
    empresa_id: Mapped[int | None] = mapped_column(ForeignKey("empresa.id", ondelete="SET NULL"))
    # Usuario de Supabase Auth; se enlaza en el primer ingreso (RF-AUT-04).
    auth_uid: Mapped[uuid.UUID | None] = mapped_column(Uuid, unique=True)
    activo: Mapped[bool] = mapped_column(server_default=true())
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Rol(Base):
    __tablename__ = "rol"

    id: Mapped[int] = mapped_column(primary_key=True)
    # admin, gerencia, oficina_tecnica, planificacion, capataz, mandante, lectura
    nombre: Mapped[str] = mapped_column(String(40), unique=True)
    descripcion: Mapped[str | None] = mapped_column(String(200))


class Permiso(Base):
    __tablename__ = "permiso"
    __table_args__ = (CheckConstraint(f"accion IN ({ACCIONES_SQL})", name="accion_valida"),)

    rol_id: Mapped[int] = mapped_column(ForeignKey("rol.id", ondelete="CASCADE"), primary_key=True)
    modulo: Mapped[str] = mapped_column(String(40), primary_key=True)
    accion: Mapped[str] = mapped_column(String(10), primary_key=True)


class Proyecto(Base):
    __tablename__ = "proyecto"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True)
    nombre: Mapped[str] = mapped_column(String(160))
    direccion: Mapped[str | None] = mapped_column(String(240))
    inicio: Mapped[date | None] = mapped_column(Date)
    termino: Mapped[date | None] = mapped_column(Date)
    mandante_id: Mapped[int | None] = mapped_column(ForeignKey("empresa.id", ondelete="RESTRICT"))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Perfil(Base):
    """Rol de una persona en un proyecto (RF-ROL-01)."""

    __tablename__ = "perfil"
    __table_args__ = (UniqueConstraint("persona_id", "proyecto_id", "rol_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    persona_id: Mapped[int] = mapped_column(ForeignKey("persona.id", ondelete="CASCADE"))
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="CASCADE"))
    rol_id: Mapped[int] = mapped_column(ForeignKey("rol.id", ondelete="RESTRICT"))


class Invitacion(Base):
    """Permite el primer ingreso de un correo con un rol en un proyecto (RF-AUT-04)."""

    __tablename__ = "invitacion"

    id: Mapped[int] = mapped_column(primary_key=True)
    correo: Mapped[str] = mapped_column(String(254), index=True)
    nombre: Mapped[str] = mapped_column(String(120))
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="CASCADE"))
    rol_id: Mapped[int] = mapped_column(ForeignKey("rol.id", ondelete="RESTRICT"))
    creada_por_id: Mapped[int | None] = mapped_column(ForeignKey("persona.id", ondelete="SET NULL"))
    vence_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    aceptada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Auditoria(Base):
    """Quién cambió qué y cuándo (RF-ROL-06, RNF-07)."""

    __tablename__ = "auditoria"
    __table_args__ = (Index("ix_auditoria_entidad", "entidad", "entidad_id"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    persona_id: Mapped[int | None] = mapped_column(ForeignKey("persona.id", ondelete="SET NULL"))
    entidad: Mapped[str] = mapped_column(String(40))
    entidad_id: Mapped[str] = mapped_column(String(64))
    accion: Mapped[str] = mapped_column(String(20))
    antes: Mapped[dict[str, Any] | None] = mapped_column(JSONVariant)
    despues: Mapped[dict[str, Any] | None] = mapped_column(JSONVariant)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# --- Datos maestros (change add-master-data) ---------------------------------------------

Pct = Numeric(5, 2)  # porcentajes de 0 a 100
Cantidad = Numeric(14, 3)
Monto = Numeric(16, 2)
ValorUf = Numeric(10, 2)
Fraccion = Numeric(5, 4)  # de 0 a 1


class TipoEmpresa(StrEnum):
    CONSTRUCTORA = "constructora"
    MANDANTE = "mandante"
    SUBCONTRATO = "subcontrato"


class TipoContrato(StrEnum):
    PRECIO_UNITARIO = "precio_unitario"
    SUMA_ALZADA = "suma_alzada"


class Moneda(StrEnum):
    CLP = "CLP"
    UF = "UF"


class Reajuste(StrEnum):
    UF = "uf"
    NINGUNO = "ninguno"


class Periodicidad(StrEnum):
    MENSUAL = "mensual"
    QUINCENAL = "quincenal"


class Evidencia(StrEnum):
    FOTO = "foto"
    VIDEO = "video"
    DOCUMENTO = "documento"


def _en(columna: str, valores: type[StrEnum]) -> str:
    return f"{columna} IN ({', '.join(repr(v.value) for v in valores)})"


def _pct(columna: str) -> str:
    return f"{columna} >= 0 AND {columna} <= 100"


class Empresa(Base):
    """Constructora, mandante o subcontrato; se comparte entre proyectos (RF-MAN-01)."""

    __tablename__ = "empresa"
    __table_args__ = (CheckConstraint(_en("tipo", TipoEmpresa), name="tipo_valido"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    rut: Mapped[str] = mapped_column(String(12), unique=True)
    razon_social: Mapped[str] = mapped_column(String(160))
    tipo: Mapped[str] = mapped_column(String(20))
    activo: Mapped[bool] = mapped_column(server_default=true())
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Contrato(Base):
    """Contrato con el mandante y sus reglas de pago (RF-MAN-03)."""

    __tablename__ = "contrato"
    __table_args__ = (
        UniqueConstraint("proyecto_id", "codigo"),
        CheckConstraint(_en("tipo", TipoContrato), name="tipo_valido"),
        CheckConstraint(_en("moneda", Moneda), name="moneda_valida"),
        CheckConstraint(_en("reajuste", Reajuste), name="reajuste_valido"),
        CheckConstraint(_en("periodicidad", Periodicidad), name="periodicidad_valida"),
        CheckConstraint(_pct("retencion_pct"), name="retencion_valida"),
        CheckConstraint(_pct("anticipo_pct"), name="anticipo_valido"),
        CheckConstraint(_pct("amortizacion_pct"), name="amortizacion_valida"),
        CheckConstraint("dia_corte >= 1 AND dia_corte <= 31", name="dia_corte_valido"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="RESTRICT"))
    mandante_id: Mapped[int | None] = mapped_column(ForeignKey("empresa.id", ondelete="RESTRICT"))
    codigo: Mapped[str] = mapped_column(String(40))
    nombre: Mapped[str] = mapped_column(String(200))
    tipo: Mapped[str] = mapped_column(String(20))
    moneda: Mapped[str] = mapped_column(String(3), server_default="CLP")
    retencion_pct: Mapped[Decimal] = mapped_column(Pct, server_default="0")
    anticipo_pct: Mapped[Decimal] = mapped_column(Pct, server_default="0")
    amortizacion_pct: Mapped[Decimal] = mapped_column(Pct, server_default="0")
    reajuste: Mapped[str] = mapped_column(String(10), server_default="ninguno")
    periodicidad: Mapped[str] = mapped_column(String(10), server_default="mensual")
    dia_corte: Mapped[int] = mapped_column(SmallInteger, server_default="25")
    # UF de la fecha base del contrato, para el reajuste de contratos en pesos.
    uf_base: Mapped[Decimal | None] = mapped_column(ValorUf)
    activo: Mapped[bool] = mapped_column(server_default=true())
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Partida(Base):
    """Ítem del itemizado del contrato (RF-MAN-04). El total se calcula, no se guarda."""

    __tablename__ = "partida"
    __table_args__ = (
        UniqueConstraint("contrato_id", "codigo"),
        CheckConstraint("cantidad >= 0", name="cantidad_valida"),
        CheckConstraint("precio_unitario >= 0", name="precio_valido"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="RESTRICT"))
    contrato_id: Mapped[int] = mapped_column(ForeignKey("contrato.id", ondelete="RESTRICT"))
    codigo: Mapped[str] = mapped_column(String(20))
    descripcion: Mapped[str] = mapped_column(String(240))
    unidad: Mapped[str] = mapped_column(String(10))
    cantidad: Mapped[Decimal] = mapped_column(Cantidad)
    precio_unitario: Mapped[Decimal] = mapped_column(Monto)
    activo: Mapped[bool] = mapped_column(server_default=true())
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Turno(Base):
    """Turno de trabajo; por defecto día 08:00 a 20:00 y noche 20:00 a 08:00 (RF-MAN-07)."""

    __tablename__ = "turno"
    __table_args__ = (
        UniqueConstraint("proyecto_id", "codigo"),
        CheckConstraint("inicio <> fin", name="horario_valido"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="RESTRICT"))
    codigo: Mapped[str] = mapped_column(String(10))
    nombre: Mapped[str] = mapped_column(String(60))
    inicio: Mapped[time] = mapped_column(Time)
    fin: Mapped[time] = mapped_column(Time)
    activo: Mapped[bool] = mapped_column(server_default=true())


class Cuadrilla(Base):
    """Cuadrilla de terreno (RF-MAN-05)."""

    __tablename__ = "cuadrilla"
    __table_args__ = (UniqueConstraint("proyecto_id", "codigo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="RESTRICT"))
    codigo: Mapped[str] = mapped_column(String(20))
    nombre: Mapped[str] = mapped_column(String(80))
    especialidad: Mapped[str] = mapped_column(String(60))
    activo: Mapped[bool] = mapped_column(server_default=true())
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CuadrillaTurno(Base):
    """Capataz y dotación de una cuadrilla en un turno (RF-MAN-05)."""

    __tablename__ = "cuadrilla_turno"
    __table_args__ = (
        UniqueConstraint("cuadrilla_id", "turno_id"),
        CheckConstraint("dotacion >= 0", name="dotacion_valida"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="RESTRICT"))
    cuadrilla_id: Mapped[int] = mapped_column(ForeignKey("cuadrilla.id", ondelete="CASCADE"))
    turno_id: Mapped[int] = mapped_column(ForeignKey("turno.id", ondelete="RESTRICT"))
    capataz_id: Mapped[int | None] = mapped_column(ForeignKey("persona.id", ondelete="SET NULL"))
    dotacion: Mapped[int] = mapped_column(SmallInteger, server_default="0")


class Cwa(Base):
    """Área de construcción (Construction Work Area) del AWP (RF-MAN-08)."""

    __tablename__ = "cwa"
    __table_args__ = (UniqueConstraint("proyecto_id", "codigo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="RESTRICT"))
    codigo: Mapped[str] = mapped_column(String(20))
    nombre: Mapped[str] = mapped_column(String(160))
    activo: Mapped[bool] = mapped_column(server_default=true())


class Cwp(Base):
    """Paquete de construcción (Construction Work Package) dentro de un CWA."""

    __tablename__ = "cwp"
    __table_args__ = (UniqueConstraint("proyecto_id", "codigo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="RESTRICT"))
    cwa_id: Mapped[int] = mapped_column(ForeignKey("cwa.id", ondelete="RESTRICT"))
    codigo: Mapped[str] = mapped_column(String(20))
    nombre: Mapped[str] = mapped_column(String(160))
    activo: Mapped[bool] = mapped_column(server_default=true())


class Iwp(Base):
    """Paquete de trabajo de instalación (Installation Work Package), ligado a una partida."""

    __tablename__ = "iwp"
    __table_args__ = (
        UniqueConstraint("proyecto_id", "codigo"),
        CheckConstraint("cantidad IS NULL OR cantidad >= 0", name="cantidad_valida"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="RESTRICT"))
    cwp_id: Mapped[int] = mapped_column(ForeignKey("cwp.id", ondelete="RESTRICT"))
    partida_id: Mapped[int | None] = mapped_column(ForeignKey("partida.id", ondelete="RESTRICT"))
    cuadrilla_id: Mapped[int | None] = mapped_column(
        ForeignKey("cuadrilla.id", ondelete="RESTRICT")
    )
    codigo: Mapped[str] = mapped_column(String(20))
    nombre: Mapped[str] = mapped_column(String(200))
    cantidad: Mapped[Decimal | None] = mapped_column(Cantidad)
    activo: Mapped[bool] = mapped_column(server_default=true())


class CausaNoAvance(Base):
    """Catálogo de causas de no avance por proyecto (RF-MAN-09)."""

    __tablename__ = "causa_no_avance"
    __table_args__ = (UniqueConstraint("proyecto_id", "codigo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="RESTRICT"))
    codigo: Mapped[str] = mapped_column(String(20))
    nombre: Mapped[str] = mapped_column(String(80))
    activo: Mapped[bool] = mapped_column(server_default=true())


class DiaNoLaborable(Base):
    """Calendario de días no laborables del proyecto (RF-MAN-10)."""

    __tablename__ = "dia_no_laborable"
    __table_args__ = (UniqueConstraint("proyecto_id", "fecha"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="RESTRICT"))
    fecha: Mapped[date] = mapped_column(Date)
    motivo: Mapped[str] = mapped_column(String(120))


class PlantillaBmp(Base):
    """BMP estándar por tipo de partida, que se copia a una partida (RF-BMP-04)."""

    __tablename__ = "plantilla_bmp"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(40), unique=True)
    nombre: Mapped[str] = mapped_column(String(80))
    unidad: Mapped[str] = mapped_column(String(10))
    criterio_medicion: Mapped[str] = mapped_column(Text)
    # Lista de sub-etapas con las mismas claves que SubEtapa.
    sub_etapas: Mapped[list[dict[str, Any]]] = mapped_column(JSONVariant)
    activo: Mapped[bool] = mapped_column(server_default=true())


class Bmp(Base):
    """Versión de la base de medición y pago de una partida (RF-BMP-01, RF-BMP-05).

    Cada cambio crea una versión nueva; las anteriores no se modifican, para que un EDP
    enviado conserve la versión con que se calculó.
    """

    __tablename__ = "bmp"
    __table_args__ = (UniqueConstraint("partida_id", "version"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="RESTRICT"))
    partida_id: Mapped[int] = mapped_column(ForeignKey("partida.id", ondelete="RESTRICT"))
    version: Mapped[int] = mapped_column(SmallInteger)
    vigente_desde: Mapped[date] = mapped_column(Date)
    criterio_medicion: Mapped[str] = mapped_column(Text)
    unidad: Mapped[str] = mapped_column(String(10))
    plantilla_id: Mapped[int | None] = mapped_column(
        ForeignKey("plantilla_bmp.id", ondelete="SET NULL")
    )
    creado_por_id: Mapped[int | None] = mapped_column(ForeignKey("persona.id", ondelete="SET NULL"))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    sub_etapas: Mapped[list["SubEtapa"]] = relationship(
        order_by="SubEtapa.orden", cascade="all, delete-orphan", lazy="selectin"
    )


class SubEtapa(Base):
    """Sub-etapa de una BMP con % físico, % de pago, evidencia y documento exigido."""

    __tablename__ = "sub_etapa"
    __table_args__ = (
        UniqueConstraint("bmp_id", "orden"),
        CheckConstraint(_pct("pct_fisico"), name="pct_fisico_valido"),
        CheckConstraint(_pct("pct_pago"), name="pct_pago_valido"),
        CheckConstraint(
            "pct_pago_sin_documento IS NULL OR (" + _pct("pct_pago_sin_documento") + ")",
            name="pct_sin_documento_valido",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    bmp_id: Mapped[int] = mapped_column(ForeignKey("bmp.id", ondelete="CASCADE"))
    orden: Mapped[int] = mapped_column(SmallInteger)
    nombre: Mapped[str] = mapped_column(String(120))
    criterio: Mapped[str | None] = mapped_column(Text)
    pct_fisico: Mapped[Decimal] = mapped_column(Pct)
    pct_pago: Mapped[Decimal] = mapped_column(Pct)
    # Tipos exigidos: foto, video, documento.
    evidencia: Mapped[list[str]] = mapped_column(JSONVariant)
    evidencia_detalle: Mapped[str | None] = mapped_column(String(200))
    documento_exigido: Mapped[str | None] = mapped_column(String(160))
    # % de esta sub-etapa que se paga mientras falta el documento exigido.
    pct_pago_sin_documento: Mapped[Decimal | None] = mapped_column(Pct)


# --- Estado de pago (change add-edp-review) ---


class EstadoReporte(StrEnum):
    RECIBIDO = "recibido"
    PROCESADO = "procesado"
    ERROR = "error"


class TipoAdjunto(StrEnum):
    FOTO = "foto"
    VIDEO = "video"
    AUDIO = "audio"
    DOCUMENTO = "documento"


class EstadoAvance(StrEnum):
    PROPUESTO = "propuesto"
    VALIDADO = "validado"
    VALIDADO_PARCIAL = "validado_parcial"
    RESPALDO_PEDIDO = "respaldo_pedido"
    OBSERVADO = "observado"
    RECHAZADO = "rechazado"


class EstadoEdp(StrEnum):
    EN_REVISION = "en_revision"
    ENVIADO = "enviado"
    APROBADO = "aprobado"
    OBSERVADO = "observado"


class DecisionMandante(StrEnum):
    PENDIENTE = "pendiente"
    APROBADA = "aprobada"
    OBSERVADA = "observada"
    RESPALDO = "respaldo"
    RECHAZADA = "rechazada"


def _fraccion(columna: str) -> str:
    return f"{columna} >= 0 AND {columna} <= 1"


class IndiceUf(Base):
    """Valor diario de la UF, para el reajuste y los contratos en UF (sintético en la demo)."""

    __tablename__ = "indice_uf"
    __table_args__ = (CheckConstraint("valor > 0", name="valor_valido"),)

    fecha: Mapped[date] = mapped_column(Date, primary_key=True)
    valor: Mapped[Decimal] = mapped_column(ValorUf)


class Reporte(Base):
    """Reporte de terreno de un capataz: texto, audio, fotos o documentos (RF-MOV, RF-AGT-01).

    `id_cliente` lo genera la app para que un reintento sin conexión no duplique el reporte.
    """

    __tablename__ = "reporte"
    __table_args__ = (
        UniqueConstraint("persona_id", "id_cliente"),
        CheckConstraint(_en("estado", EstadoReporte), name="estado_valido"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="RESTRICT"))
    persona_id: Mapped[int] = mapped_column(ForeignKey("persona.id", ondelete="RESTRICT"))
    cuadrilla_id: Mapped[int | None] = mapped_column(
        ForeignKey("cuadrilla.id", ondelete="SET NULL")
    )
    turno_id: Mapped[int | None] = mapped_column(ForeignKey("turno.id", ondelete="SET NULL"))
    id_cliente: Mapped[str] = mapped_column(String(64))
    canal: Mapped[str] = mapped_column(String(20), server_default="app")
    texto: Mapped[str | None] = mapped_column(Text)
    transcripcion: Mapped[str | None] = mapped_column(Text)
    # Respuesta del agente al capataz; nunca lleva montos (RF-MOV-11).
    respuesta: Mapped[str | None] = mapped_column(Text)
    estado: Mapped[str] = mapped_column(String(20), server_default="recibido")
    causa_no_avance_id: Mapped[int | None] = mapped_column(
        ForeignKey("causa_no_avance.id", ondelete="SET NULL")
    )
    # Salida validada del agente: avances, evidencia faltante y alternativas. Nunca montos.
    resultado: Mapped[dict[str, Any] | None] = mapped_column(JSONVariant)
    recibido_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    adjuntos: Mapped[list["Adjunto"]] = relationship(
        order_by="Adjunto.id", cascade="all, delete-orphan", lazy="selectin"
    )


class Adjunto(Base):
    """Evidencia de un reporte: archivo en Supabase Storage (tabla `evidencia`)."""

    __tablename__ = "evidencia"
    __table_args__ = (CheckConstraint(_en("tipo", TipoAdjunto), name="tipo_valido"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    reporte_id: Mapped[int] = mapped_column(ForeignKey("reporte.id", ondelete="CASCADE"))
    tipo: Mapped[str] = mapped_column(String(12))
    ruta: Mapped[str] = mapped_column(String(300))
    nombre: Mapped[str | None] = mapped_column(String(200))
    # Si es un documento exigido por la BMP, cuál (por ejemplo "Protocolo de torque firmado").
    documento: Mapped[str | None] = mapped_column(String(160))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AvancePropuesto(Base):
    """Avance físico acumulado de una sub-etapa en un IWP, propuesto por el agente o por OT.

    El agente propone avance y confianza; nunca montos. Oficina técnica valida, valida parcial
    (factor sobre el incremento), pide respaldo u observa (RF-AGT-02, RF-AGT-03, RF-EDP-03).
    """

    __tablename__ = "avance_propuesto"
    __table_args__ = (
        CheckConstraint(_fraccion("avance"), name="avance_valido"),
        CheckConstraint(
            "confianza IS NULL OR (" + _fraccion("confianza") + ")", name="confianza_valida"
        ),
        CheckConstraint(_fraccion("factor_validacion"), name="factor_valido"),
        CheckConstraint(_en("estado", EstadoAvance), name="estado_valido"),
        Index("ix_avance_iwp_fecha", "iwp_id", "sub_etapa_orden", "fecha"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="RESTRICT"))
    iwp_id: Mapped[int] = mapped_column(ForeignKey("iwp.id", ondelete="RESTRICT"))
    # Orden de la sub-etapa en la BMP de la partida del IWP.
    sub_etapa_orden: Mapped[int] = mapped_column(SmallInteger)
    reporte_id: Mapped[int | None] = mapped_column(ForeignKey("reporte.id", ondelete="SET NULL"))
    # Para mostrar a oficina técnica las fotos del reporte que respalda el avance.
    reporte: Mapped["Reporte | None"] = relationship(lazy="select")
    fecha: Mapped[date] = mapped_column(Date)
    avance: Mapped[Decimal] = mapped_column(Fraccion)
    confianza: Mapped[Decimal | None] = mapped_column(Numeric(4, 3))
    documento_presente: Mapped[bool] = mapped_column(server_default=sql_false())
    explicacion: Mapped[str | None] = mapped_column(Text)
    causa_no_avance_id: Mapped[int | None] = mapped_column(
        ForeignKey("causa_no_avance.id", ondelete="SET NULL")
    )
    estado: Mapped[str] = mapped_column(String(20), server_default="propuesto")
    factor_validacion: Mapped[Decimal] = mapped_column(Numeric(4, 3), server_default="1")
    comentario: Mapped[str | None] = mapped_column(Text)
    revisado_por_id: Mapped[int | None] = mapped_column(
        ForeignKey("persona.id", ondelete="SET NULL")
    )
    revisado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Edp(Base):
    """Estado de pago de un contrato al corte (RF-EDP-01, RF-EDP-05).

    Al enviarlo queda inmutable; una corrección crea una revisión nueva con el mismo número.
    """

    __tablename__ = "edp"
    __table_args__ = (
        UniqueConstraint("contrato_id", "numero", "revision"),
        CheckConstraint(_en("estado", EstadoEdp), name="estado_valido"),
        CheckConstraint(_en("moneda", Moneda), name="moneda_valida"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    proyecto_id: Mapped[int] = mapped_column(ForeignKey("proyecto.id", ondelete="RESTRICT"))
    contrato_id: Mapped[int] = mapped_column(ForeignKey("contrato.id", ondelete="RESTRICT"))
    numero: Mapped[int] = mapped_column(SmallInteger)
    revision: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    periodo_desde: Mapped[date | None] = mapped_column(Date)
    corte: Mapped[date] = mapped_column(Date)
    estado: Mapped[str] = mapped_column(String(20), server_default="en_revision")
    moneda: Mapped[str] = mapped_column(String(3))
    uf_base: Mapped[Decimal | None] = mapped_column(ValorUf)
    uf_corte: Mapped[Decimal | None] = mapped_column(ValorUf)
    bruto: Mapped[Decimal] = mapped_column(Monto)
    reajuste: Mapped[Decimal] = mapped_column(Monto)
    retencion: Mapped[Decimal] = mapped_column(Monto)
    amortizacion: Mapped[Decimal] = mapped_column(Monto)
    descuentos: Mapped[Decimal] = mapped_column(Monto)
    neto: Mapped[Decimal] = mapped_column(Monto)
    neto_clp: Mapped[Decimal | None] = mapped_column(Monto)
    armado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    enviado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    enviado_por_id: Mapped[int | None] = mapped_column(
        ForeignKey("persona.id", ondelete="SET NULL")
    )

    lineas: Mapped[list["EdpLinea"]] = relationship(
        order_by="EdpLinea.codigo", cascade="all, delete-orphan", lazy="selectin"
    )


class EdpLinea(Base):
    """Línea del EDP por partida, con copia de los datos usados y su trazabilidad (RF-EDP-07)."""

    __tablename__ = "edp_linea"
    __table_args__ = (
        UniqueConstraint("edp_id", "partida_id"),
        CheckConstraint(_en("decision_mandante", DecisionMandante), name="decision_valida"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    edp_id: Mapped[int] = mapped_column(ForeignKey("edp.id", ondelete="CASCADE"))
    partida_id: Mapped[int] = mapped_column(ForeignKey("partida.id", ondelete="RESTRICT"))
    # Versión de la BMP con que se calculó; queda congelada con el EDP.
    bmp_id: Mapped[int | None] = mapped_column(ForeignKey("bmp.id", ondelete="RESTRICT"))
    codigo: Mapped[str] = mapped_column(String(20))
    descripcion: Mapped[str] = mapped_column(String(240))
    unidad: Mapped[str] = mapped_column(String(10))
    precio_unitario: Mapped[Decimal] = mapped_column(Monto)
    cantidad_contrato: Mapped[Decimal] = mapped_column(Cantidad)
    cantidad_anterior: Mapped[Decimal] = mapped_column(Cantidad)
    cantidad_periodo: Mapped[Decimal] = mapped_column(Cantidad)
    cantidad_acumulada: Mapped[Decimal] = mapped_column(Cantidad)
    monto_anterior: Mapped[Decimal] = mapped_column(Monto)
    monto_periodo: Mapped[Decimal] = mapped_column(Monto)
    monto_acumulado: Mapped[Decimal] = mapped_column(Monto)
    pct_acumulado: Mapped[Decimal] = mapped_column(Numeric(7, 2))
    pendiente_documento: Mapped[Decimal] = mapped_column(Cantidad)
    sobre_contrato: Mapped[bool] = mapped_column(server_default=sql_false())
    # Detalle por IWP y sub-etapa: avance, ganado, anterior, período y pendientes.
    detalle: Mapped[list[dict[str, Any]]] = mapped_column(JSONVariant)
    requiere_revision: Mapped[bool] = mapped_column(server_default=sql_false())
    motivo_revision: Mapped[str | None] = mapped_column(Text)
    decision_mandante: Mapped[str] = mapped_column(String(20), server_default="pendiente")
    comentario_mandante: Mapped[str | None] = mapped_column(Text)
