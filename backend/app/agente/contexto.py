"""Contexto del reporte: quién informa, de qué cuadrilla y turno, y qué tareas tiene (RF-AGT-01).

El contexto que ve el agente no lleva precios, montos ni % de pago: solo tareas, sub-etapas,
avance físico y la evidencia que exige la BMP. Así ninguna respuesta puede filtrar montos.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.maestros.bmp import bmp_vigente
from app.maestros.turnos import ZONA_OBRA, asignacion_del_capataz
from app.models import (
    AvancePropuesto,
    CausaNoAvance,
    Cuadrilla,
    CuadrillaTurno,
    EstadoAvance,
    Iwp,
    Partida,
    Persona,
    Turno,
)

PENDIENTES_DE_OT = (EstadoAvance.PROPUESTO, EstadoAvance.RESPALDO_PEDIDO, EstadoAvance.OBSERVADO)


@dataclass
class SubEtapaCtx:
    orden: int
    nombre: str
    criterio: str | None
    evidencia: list[str]
    evidencia_detalle: str | None
    documento_exigido: str | None
    avance: Decimal  # avance físico acumulado de la sub-etapa, 0 a 1
    documento_presente: bool
    # El último avance aún no lo valida oficina técnica (no cuenta como terminado; RF-PRG-10).
    en_revision: bool = False


@dataclass
class TareaCtx:
    iwp_id: int
    codigo: str
    nombre: str
    partida: str
    unidad: str
    cantidad: Decimal | None
    sub_etapas: list[SubEtapaCtx]

    @property
    def pendiente(self) -> bool:
        return any(s.avance < 1 for s in self.sub_etapas)

    def sub_etapa(self, orden: int) -> SubEtapaCtx | None:
        return next((s for s in self.sub_etapas if s.orden == orden), None)


@dataclass
class Contexto:
    proyecto_id: int
    persona_id: int
    capataz: str
    fecha: date
    hora: str
    cuadrilla_id: int | None = None
    cuadrilla: str | None = None
    turno_id: int | None = None
    turno: str | None = None
    tareas: list[TareaCtx] = field(default_factory=list)
    causas: list[tuple[int, str, str]] = field(default_factory=list)  # (id, código, nombre)

    def tarea(self, codigo: str) -> TareaCtx | None:
        return next((t for t in self.tareas if t.codigo == codigo), None)


def _ultimo_avance(db: Session, iwp_id: int, orden: int, fecha: date) -> AvancePropuesto | None:
    return db.scalar(
        select(AvancePropuesto)
        .where(
            AvancePropuesto.iwp_id == iwp_id,
            AvancePropuesto.sub_etapa_orden == orden,
            AvancePropuesto.fecha <= fecha,
            AvancePropuesto.estado != EstadoAvance.RECHAZADO,
        )
        .order_by(AvancePropuesto.fecha.desc(), AvancePropuesto.id.desc())
        .limit(1)
    )


def _asignacion(
    db: Session, proyecto_id: int, persona_id: int, cuando: datetime
) -> CuadrillaTurno | None:
    """La del turno que cubre la hora; si informa fuera de turno, la primera que tenga."""
    asignacion = asignacion_del_capataz(db, proyecto_id, persona_id, cuando)
    if asignacion is not None:
        return asignacion
    return db.scalar(
        select(CuadrillaTurno)
        .join(Turno, Turno.id == CuadrillaTurno.turno_id)
        .where(
            CuadrillaTurno.proyecto_id == proyecto_id,
            CuadrillaTurno.capataz_id == persona_id,
        )
        .order_by(Turno.inicio)
        .limit(1)
    )


def armar_contexto(db: Session, proyecto_id: int, persona: Persona, cuando: datetime) -> Contexto:
    local = cuando.astimezone(ZONA_OBRA)
    ctx = Contexto(
        proyecto_id=proyecto_id,
        persona_id=persona.id,
        capataz=persona.nombre,
        fecha=local.date(),
        hora=local.strftime("%H:%M"),
    )
    ctx.causas = [
        (c.id, c.codigo, c.nombre)
        for c in db.scalars(
            select(CausaNoAvance)
            .where(CausaNoAvance.proyecto_id == proyecto_id, CausaNoAvance.activo.is_(True))
            .order_by(CausaNoAvance.id)
        )
    ]
    asignacion = _asignacion(db, proyecto_id, persona.id, cuando)
    if asignacion is None:
        return ctx
    cuadrilla = db.get(Cuadrilla, asignacion.cuadrilla_id)
    turno = db.get(Turno, asignacion.turno_id)
    ctx.cuadrilla_id = asignacion.cuadrilla_id
    ctx.turno_id = asignacion.turno_id
    ctx.cuadrilla = f"{cuadrilla.codigo} {cuadrilla.nombre}" if cuadrilla else None
    ctx.turno = turno.nombre if turno else None

    filas = db.execute(
        select(Iwp, Partida)
        .join(Partida, Partida.id == Iwp.partida_id)
        .where(Iwp.cuadrilla_id == asignacion.cuadrilla_id, Iwp.activo.is_(True))
        .order_by(Iwp.codigo)
    ).all()
    for iwp, partida in filas:
        bmp = bmp_vigente(db, partida.id, ctx.fecha)
        if bmp is None:
            continue
        sub_etapas = []
        for se in sorted(bmp.sub_etapas, key=lambda s: s.orden):
            ultimo = _ultimo_avance(db, iwp.id, se.orden, ctx.fecha)
            sub_etapas.append(
                SubEtapaCtx(
                    orden=se.orden,
                    nombre=se.nombre,
                    criterio=se.criterio,
                    evidencia=list(se.evidencia or []),
                    evidencia_detalle=se.evidencia_detalle,
                    documento_exigido=se.documento_exigido,
                    avance=ultimo.avance if ultimo else Decimal(0),
                    documento_presente=bool(ultimo and ultimo.documento_presente),
                    en_revision=bool(ultimo and ultimo.estado in PENDIENTES_DE_OT),
                )
            )
        ctx.tareas.append(
            TareaCtx(
                iwp_id=iwp.id,
                codigo=iwp.codigo,
                nombre=iwp.nombre,
                partida=partida.descripcion,
                unidad=bmp.unidad,
                cantidad=iwp.cantidad,
                sub_etapas=sub_etapas,
            )
        )
    return ctx


def contexto_para_el_modelo(ctx: Contexto) -> str:
    """Texto del contexto para el prompt. Sin precios, montos ni % de pago."""
    lineas = [
        f"Capataz: {ctx.capataz}. Fecha {ctx.fecha.isoformat()}, hora {ctx.hora} (Chile).",
        f"Cuadrilla: {ctx.cuadrilla or 'sin asignar'}. Turno: {ctx.turno or 'sin turno'}.",
        "",
        "Tareas de la cuadrilla (IWP), con sus sub-etapas y el avance físico acumulado:",
    ]
    for t in ctx.tareas:
        cantidad = f"{t.cantidad.normalize():f} {t.unidad}" if t.cantidad is not None else t.unidad
        lineas.append(f"- {t.codigo} {t.nombre} ({t.partida}; cantidad {cantidad})")
        for s in t.sub_etapas:
            exige = ", ".join(s.evidencia) or "sin evidencia exigida"
            if s.evidencia_detalle:
                exige += f" ({s.evidencia_detalle})"
            doc = ""
            if s.documento_exigido:
                estado = "registrado" if s.documento_presente else "no registrado"
                doc = f"; documento exigido: {s.documento_exigido} ({estado})"
            lineas.append(
                f"    sub-etapa {s.orden} {s.nombre}: avance {round(s.avance * 100)} %; "
                f"evidencia: {exige}{doc}"
            )
    lineas.append("")
    lineas.append("Causas de no avance: " + ", ".join(f"{c} ({n})" for _, c, n in ctx.causas))
    return "\n".join(lineas)
