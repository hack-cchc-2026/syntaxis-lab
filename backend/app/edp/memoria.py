"""Memoria de observaciones del mandante (add-edp-review 3.4, RF-EDP-08).

Las observaciones, pedidos de respaldo y rechazos del mandante quedan en las líneas de los EDP
ya enviados. Al armar el siguiente, oficina técnica ve antes de enviar lo que el mandante ya
objetó: la misma partida en una revisión del EDP observado y, si el mandante rechazó antes por
un documento, cada partida que hoy tiene documentos pendientes.
"""

import re
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import DecisionMandante, Edp, EdpLinea

VERBOS = {
    DecisionMandante.OBSERVADA: "observó",
    DecisionMandante.RESPALDO: "pidió respaldo de",
    DecisionMandante.RECHAZADA: "rechazó",
}
# Comentarios que hablan de un documento que faltó: protocolo, certificado, registro, etc.
DOCUMENTO = re.compile(r"protocolo|documento|certificad|registro|acta|dossier|ensayo", re.I)


@dataclass(frozen=True)
class Observacion:
    numero: int
    revision: int
    codigo: str
    decision: str
    comentario: str

    def edp(self) -> str:
        return f"EDP {self.numero}" + (f" rev. {self.revision}" if self.revision else "")


def observaciones(db: Session, contrato_id: int) -> list[Observacion]:
    """Lo que el mandante objetó en los EDP del contrato, del más antiguo al más reciente."""
    filas = db.execute(
        select(
            Edp.numero,
            Edp.revision,
            EdpLinea.codigo,
            EdpLinea.decision_mandante,
            EdpLinea.comentario_mandante,
        )
        .join(EdpLinea, EdpLinea.edp_id == Edp.id)
        .where(Edp.contrato_id == contrato_id, EdpLinea.decision_mandante.in_(list(VERBOS)))
        .order_by(Edp.numero, Edp.revision, EdpLinea.codigo)
    ).all()
    return [Observacion(n, r, c, d, (t or "").strip()) for n, r, c, d, t in filas]


def avisos(
    memoria: list[Observacion], codigo: str, pendiente_documento: Decimal, numero: int
) -> list[str]:
    """Motivos de revisión que la memoria del mandante agrega a una línea con avances pendientes.

    `numero` es el del EDP que se arma: si es una revisión, la observación del mismo número sobre
    la misma partida se muestra tal cual.
    """
    motivos = [
        f"El mandante {VERBOS[DecisionMandante(o.decision)]} esta partida en el {o.edp()}: "
        f"«{o.comentario}»"
        for o in memoria
        if o.numero == numero and o.codigo == codigo
    ]
    if pendiente_documento > 0:
        previa = next((o for o in reversed(memoria) if DOCUMENTO.search(o.comentario)), None)
        if previa is not None and not (previa.numero == numero and previa.codigo == codigo):
            misma = "esta partida" if previa.codigo == codigo else f"la partida {previa.codigo}"
            motivos.append(
                f"Riesgo de rechazo: el mandante {VERBOS[DecisionMandante(previa.decision)]} "
                f"{misma} en el {previa.edp()} por «{previa.comentario}» y aquí faltan documentos"
            )
    return motivos
