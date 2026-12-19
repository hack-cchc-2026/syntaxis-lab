"""Tablas base de acceso (change add-auth-roles, tarea 1.4).

Persona, rol, permiso, perfil (rol de una persona en un proyecto), proyecto y auditoría.
Ver docs/SRS.md secciones 5 y 7.
"""

import uuid
from datetime import date, datetime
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
    String,
    UniqueConstraint,
    Uuid,
    func,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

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
