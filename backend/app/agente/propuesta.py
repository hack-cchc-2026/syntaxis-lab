"""Salida del agente: esquema, validación contra el contexto y filtro sin montos (RF-AGT-02).

El modelo interpreta; esta capa decide qué se guarda. Un IWP o una sub-etapa que no están en las
tareas de la cuadrilla se descartan, el avance nunca retrocede y la causa debe ser del catálogo.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field

from app.agente.contexto import Contexto

UMBRAL_CONFIANZA = Decimal("0.85")


class AvanceAgente(BaseModel):
    iwp: str
    sub_etapa: int
    avance: float = Field(description="Avance físico acumulado de la sub-etapa, de 0 a 1")
    confianza: float = Field(description="Confianza de 0 a 1 en que el avance es correcto")
    documento_presente: bool = Field(
        description="True solo si el reporte trae el documento exigido por la sub-etapa"
    )
    explicacion: str


class PropuestaAgente(BaseModel):
    avances: list[AvanceAgente]
    evidencia_faltante: list[str]
    causa_no_avance: str | None
    alternativas: list[str]
    mensaje: str
    respuestas_rapidas: list[str]


# JSON Schema para `output_config.format`: todo requerido y sin propiedades extra.
ESQUEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "avances": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "iwp": {"type": "string", "description": "Código del IWP, por ejemplo IWP-113"},
                    "sub_etapa": {"type": "integer", "description": "Orden de la sub-etapa"},
                    "avance": {
                        "type": "number",
                        "description": "Avance físico ACUMULADO de la sub-etapa, de 0 a 1",
                    },
                    "confianza": {"type": "number", "description": "De 0 a 1"},
                    "documento_presente": {"type": "boolean"},
                    "explicacion": {
                        "type": "string",
                        "description": "Qué se ve o se dice que respalda el avance, en una frase",
                    },
                },
                "required": [
                    "iwp",
                    "sub_etapa",
                    "avance",
                    "confianza",
                    "documento_presente",
                    "explicacion",
                ],
                "additionalProperties": False,
            },
        },
        "evidencia_faltante": {"type": "array", "items": {"type": "string"}},
        "causa_no_avance": {
            "anyOf": [{"type": "string"}, {"type": "null"}],
            "description": "Código de la causa del catálogo si la cuadrilla no pudo avanzar",
        },
        "alternativas": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Códigos de 2 o 3 IWP que la cuadrilla puede hacer en vez",
        },
        "mensaje": {"type": "string", "description": "Respuesta breve al capataz, sin montos"},
        "respuestas_rapidas": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "avances",
        "evidencia_faltante",
        "causa_no_avance",
        "alternativas",
        "mensaje",
        "respuestas_rapidas",
    ],
    "additionalProperties": False,
}


# Cifras en pesos o UF y palabras de pago: nada de esto llega a un capataz (RF-MOV-11).
_MONTOS = [
    re.compile(r"(?:US)?\$\s?\d[\d.,]*(?:\s?(?:MM|M|mil(?:lones)?))?", re.IGNORECASE),
    re.compile(r"\b\d[\d.,]*\s?(?:CLP|UF|pesos|millones de pesos)\b", re.IGNORECASE),
    re.compile(r"\bUF\s?\d[\d.,]*", re.IGNORECASE),
]
_PALABRAS_PAGO = re.compile(
    r"\b(?:montos?|precios?|estado de pago|EDP|factur\w*|cobr\w*|pagos?)\b", re.IGNORECASE
)


def _de_pago(oracion: str) -> bool:
    return bool(_PALABRAS_PAGO.search(oracion)) or any(p.search(oracion) for p in _MONTOS)


def sin_montos(texto: str) -> str:
    """Quita las oraciones con cifras de dinero o que hablan de pago. Para todo texto al capataz."""
    lineas = []
    for linea in texto.splitlines():
        oraciones = [o for o in re.split(r"(?<=[.!?])\s+", linea) if o and not _de_pago(o)]
        if oraciones or not linea.strip():
            lineas.append(" ".join(oraciones))
    return "\n".join(lineas).strip()


def tiene_montos(texto: str) -> bool:
    return any(p.search(texto) for p in _MONTOS)


def _fraccion(valor: float) -> Decimal:
    return min(max(Decimal(str(valor)), Decimal(0)), Decimal(1)).quantize(Decimal("0.0001"))


def validar(propuesta: PropuestaAgente, ctx: Contexto) -> dict[str, Any]:
    """Cruza la propuesta con el contexto y deja solo lo que se puede guardar."""
    avances = []
    vistos: set[tuple[str, int]] = set()
    for a in propuesta.avances:
        tarea = ctx.tarea(a.iwp.strip().upper())
        sub = tarea.sub_etapa(a.sub_etapa) if tarea else None
        if tarea is None or sub is None or (tarea.codigo, sub.orden) in vistos:
            continue
        avance = _fraccion(a.avance)
        if avance <= sub.avance:
            continue  # sin incremento: no es avance nuevo
        vistos.add((tarea.codigo, sub.orden))
        avances.append(
            {
                "iwp": tarea.codigo,
                "iwp_id": tarea.iwp_id,
                "tarea": tarea.nombre,
                "sub_etapa": sub.orden,
                "sub_etapa_nombre": sub.nombre,
                "avance_anterior": str(sub.avance),
                "avance": str(avance),
                "confianza": str(_fraccion(a.confianza).quantize(Decimal("0.001"))),
                "documento_presente": a.documento_presente or sub.documento_presente,
                "explicacion": sin_montos(a.explicacion)[:500],
            }
        )
    for a in avances:
        a["a_revision"] = Decimal(a["confianza"]) < UMBRAL_CONFIANZA

    causas = {codigo: (id_, nombre) for id_, codigo, nombre in ctx.causas}
    causa = (propuesta.causa_no_avance or "").strip().lower() or None
    if causa is not None and causa not in causas:
        causa = "otra" if "otra" in causas else None
    alternativas = [
        {"iwp": t.codigo, "tarea": t.nombre}
        for codigo in propuesta.alternativas
        if (t := ctx.tarea(codigo.strip().upper())) is not None and t.pendiente
    ][:3]
    return {
        "avances": avances,
        "evidencia_faltante": [
            e for e in (sin_montos(x)[:200] for x in propuesta.evidencia_faltante) if e
        ][:5],
        "causa_no_avance": causa,
        "causa_nombre": causas[causa][1] if causa else None,
        "causa_id": causas[causa][0] if causa else None,
        "alternativas": alternativas,
        "mensaje": sin_montos(propuesta.mensaje)[:1200],
        "respuestas_rapidas": [
            r for r in (sin_montos(x)[:60] for x in propuesta.respuestas_rapidas) if r
        ][:4],
    }
