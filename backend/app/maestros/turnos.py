"""Qué cuadrilla y turno corresponden a un capataz en un momento (RF-MAN-05).

Los reportes que manda un capataz quedan asociados a la cuadrilla y al turno que tiene
asignados a esa hora; el turno noche cruza la medianoche (20:00 a 08:00).
"""

from datetime import datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Cuadrilla, CuadrillaTurno, Turno

ZONA_OBRA = ZoneInfo("America/Santiago")


def turno_cubre(inicio: time, fin: time, hora: time) -> bool:
    if inicio < fin:
        return inicio <= hora < fin
    return hora >= inicio or hora < fin


def asignacion_del_capataz(
    db: Session, proyecto_id: int, persona_id: int, cuando: datetime
) -> CuadrillaTurno | None:
    """Asignación activa del capataz cuyo turno cubre `cuando` (hora de Chile)."""
    hora = cuando.astimezone(ZONA_OBRA).time() if cuando.tzinfo else cuando.time()
    filas = db.execute(
        select(CuadrillaTurno, Turno)
        .join(Turno, Turno.id == CuadrillaTurno.turno_id)
        .join(Cuadrilla, Cuadrilla.id == CuadrillaTurno.cuadrilla_id)
        .where(
            CuadrillaTurno.proyecto_id == proyecto_id,
            CuadrillaTurno.capataz_id == persona_id,
            Turno.activo.is_(True),
            Cuadrilla.activo.is_(True),
        )
        .order_by(Turno.inicio)
    ).all()
    for asignacion, turno in filas:
        if turno_cubre(turno.inicio, turno.fin, hora):
            return asignacion
    return None
