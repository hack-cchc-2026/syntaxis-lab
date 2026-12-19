"""Decisión del mandante sobre el EDP enviado (add-edp-review 3.3, RF-EDP-06).

El mandante aprueba, observa, pide respaldo o rechaza cada partida y después aprueba el EDP
completo o lo devuelve con sus observaciones. Nada de esto cambia montos: si devuelve el EDP,
oficina técnica crea una revisión (`armado.crear_revision`).
"""

from sqlalchemy.orm import Session

from app.edp.armado import ErrorArmado
from app.edp.memoria import VERBOS
from app.models import DecisionMandante, Edp, EdpLinea, EstadoEdp


def _exigir_enviado(edp: Edp) -> None:
    if edp.estado != EstadoEdp.ENVIADO:
        raise ErrorArmado(f"El EDP {edp.numero} no está esperando tu decisión.")


def _objetadas(edp: Edp) -> list[str]:
    return [linea.codigo for linea in edp.lineas if linea.decision_mandante in VERBOS]


def decidir_partida(
    db: Session, edp: Edp, linea: EdpLinea, decision: DecisionMandante, comentario: str | None
) -> Edp:
    _exigir_enviado(edp)
    comentario = (comentario or "").strip() or None
    if decision in VERBOS and comentario is None:
        raise ErrorArmado("Escribe qué observas o qué respaldo necesitas.", "comentario")
    linea.decision_mandante = decision
    linea.comentario_mandante = comentario
    db.flush()
    return edp


def aprobar_edp(db: Session, edp: Edp) -> Edp:
    """Aprueba el EDP completo: las partidas sin decisión quedan aprobadas."""
    _exigir_enviado(edp)
    objetadas = _objetadas(edp)
    if objetadas:
        raise ErrorArmado(
            f"Tienes partidas observadas ({', '.join(objetadas)}): devuelve el EDP con tus "
            "observaciones o cambia esas decisiones para aprobarlo."
        )
    for linea in edp.lineas:
        linea.decision_mandante = DecisionMandante.APROBADA
    edp.estado = EstadoEdp.APROBADO
    db.flush()
    return edp


def devolver_edp(db: Session, edp: Edp) -> Edp:
    """Devuelve el EDP a oficina técnica con las partidas observadas, con respaldo o rechazadas."""
    _exigir_enviado(edp)
    if not _objetadas(edp):
        raise ErrorArmado(
            "Para devolver el EDP, observa, pide respaldo o rechaza al menos una partida."
        )
    edp.estado = EstadoEdp.OBSERVADO
    db.flush()
    return edp
