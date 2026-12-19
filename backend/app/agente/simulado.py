"""Modo simulado del agente: reglas fijas cuando no hay API key (RNF-02, design.md decisión 2).

Sirve para la demo sin conexión y para las pruebas. Reconoce el IWP por código o por palabras
del nombre, la cantidad ("12 de 12", "40 %", "listos") y las causas típicas de no avance.
"""

from __future__ import annotations

import re
import unicodedata
from decimal import Decimal

from app.agente.contexto import Contexto, SubEtapaCtx, TareaCtx
from app.agente.propuesta import AvanceAgente, PropuestaAgente

CAUSAS = [
    ("clima", ("lluvia", "llueve", "viento", "nieve", "tormenta", "clima", "temporal")),
    ("materiales", ("no llego", "no llegaron", "faltan", "falta material", "pernos", "material")),
    ("equipos", ("grua", "camion pluma", "equipo", "maquina")),
    ("permisos", ("permiso", "bloqueo", "liberacion")),
    ("planos", ("plano", "ingenieria", "revision de plano")),
]
NO_AVANCE = ("no avanz", "no pudimos", "parados", "detenid", "suspend", "sin avance")
VAGO = ("borros", "no se ve", "oscur")
PALABRAS_VACIAS = {"de", "la", "el", "los", "las", "y", "a", "en", "del", "al", "nivel", "con"}


def _normal(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sin_tildes.lower()


def _palabras(texto: str) -> set[str]:
    return {p for p in re.findall(r"[a-z0-9]+", _normal(texto)) if p not in PALABRAS_VACIAS}


def _tarea(texto: str, ctx: Contexto) -> TareaCtx | None:
    codigo = re.search(r"iwp[\s-]?(\d{3})", _normal(texto))
    if codigo:
        return ctx.tarea(f"IWP-{codigo.group(1)}")
    palabras = _palabras(texto)
    mejor, puntos = None, 0
    for t in ctx.tareas:
        coincidencias = len(palabras & _palabras(t.nombre))
        if coincidencias > puntos and t.pendiente:
            mejor, puntos = t, coincidencias
    if mejor is not None:
        return mejor
    return next((t for t in ctx.tareas if t.pendiente), None)


def _sub_etapa(texto: str, tarea: TareaCtx) -> SubEtapaCtx | None:
    palabras = _palabras(texto)
    for s in tarea.sub_etapas:
        if s.avance < 1 and palabras & _palabras(s.nombre):
            return s
    return next((s for s in tarea.sub_etapas if s.avance < 1), None)


def _avance(texto: str, tarea: TareaCtx, sub: SubEtapaCtx) -> Decimal | None:
    t = _normal(texto)
    if m := re.search(r"(\d+(?:[.,]\d+)?)\s*de\s*(\d+(?:[.,]\d+)?)", t):
        hecho, total = (Decimal(x.replace(",", ".")) for x in m.groups())
        if total > 0:
            return min(hecho / total, Decimal(1))
    if m := re.search(r"(\d+(?:[.,]\d+)?)\s*%", t):
        return min(Decimal(m.group(1).replace(",", ".")) / 100, Decimal(1))
    if re.search(r"\b(list[oa]s?|terminad[oa]s?|complet[oa]s?|termine|terminamos)\b", t):
        return Decimal(1)
    if tarea.cantidad and (m := re.search(r"(\d+(?:[.,]\d+)?)\s*(t|ton|m|ml|un|kg)\b", t)):
        hecho = Decimal(m.group(1).replace(",", "."))
        return min(sub.avance + hecho / tarea.cantidad, Decimal(1))
    return None


def _causa(texto: str) -> str | None:
    t = _normal(texto)
    for codigo, claves in CAUSAS:
        if any(c in t for c in claves):
            return codigo
    return "otra" if any(c in t for c in NO_AVANCE) else None


def _pct(valor: Decimal) -> str:
    return f"{round(valor * 100)} %"


def proponer(texto: str, fotos: int, ctx: Contexto) -> PropuestaAgente:
    t = _normal(texto)
    if (elegida := re.match(r"vamos con (iwp-\d{3})", t)) and not fotos:
        tarea_elegida = ctx.tarea(elegida.group(1).upper())
        nombre = f" {tarea_elegida.codigo} {tarea_elegida.nombre}" if tarea_elegida else ""
        return PropuestaAgente(
            avances=[],
            evidencia_faltante=[],
            causa_no_avance=None,
            alternativas=[],
            mensaje=f"Perfecto, quedan con{nombre}. Cuando terminen me cuentas cuánto avanzaron.",
            respuestas_rapidas=[],
        )
    causa = _causa(texto)
    sin_avance = causa is not None and (any(c in t for c in NO_AVANCE) or not re.search(r"\d", t))
    tarea = _tarea(texto, ctx)
    sub = _sub_etapa(texto, tarea) if tarea else None
    avance = _avance(texto, tarea, sub) if tarea and sub and not sin_avance else None

    if sin_avance or avance is None or tarea is None or sub is None:
        otras = [x for x in ctx.tareas if x.pendiente and x is not tarea][:3]
        if causa:
            nombre = next((n for _, c, n in ctx.causas if c == causa), causa).lower()
            lista = "\n".join(f"• {x.codigo} {x.nombre}" for x in otras)
            mensaje = f"Anoté la causa ({nombre}) y le aviso a oficina técnica. " + (
                f"Mientras tanto la cuadrilla puede avanzar en:\n{lista}" if otras else ""
            )
            return PropuestaAgente(
                avances=[],
                evidencia_faltante=[],
                causa_no_avance=causa,
                alternativas=[x.codigo for x in otras],
                mensaje=mensaje.strip(),
                respuestas_rapidas=[f"Vamos con {x.codigo}" for x in otras[:2]],
            )
        return PropuestaAgente(
            avances=[],
            evidencia_faltante=[],
            causa_no_avance=None,
            alternativas=[],
            mensaje=(
                "No me quedó claro cuánto avanzaron. ¿Me dices la tarea y la cantidad? "
                "Por ejemplo: «IWP-113, 12 de 12 arriostramientos»."
            ),
            respuestas_rapidas=[f"{x.codigo}" for x in ctx.tareas if x.pendiente][:3],
        )

    confianza = Decimal("0.92") if fotos else Decimal("0.7")
    if any(v in t for v in VAGO):
        confianza = Decimal("0.55")
    falta = []
    if sub.documento_exigido and not sub.documento_presente:
        falta.append(sub.documento_exigido)
    if "foto" in sub.evidencia and not fotos:
        falta.append("Foto del avance")
    explicacion = (
        f"{'La foto y el mensaje indican' if fotos else 'El mensaje indica'} "
        f"{sub.nombre.lower()} al {_pct(avance)} en {tarea.nombre}."
    )
    partes = [f"Registré {tarea.codigo} {sub.nombre}: {_pct(avance)} de avance físico."]
    if confianza < Decimal("0.85"):
        partes.append("Lo revisa oficina técnica. ¿Me mandas otra foto donde se vea mejor?")
    if falta:
        partes.append(f"Falta {', '.join(falta)}. ¿Me lo mandas?")
    rapidas = []
    if sub.documento_exigido and not sub.documento_presente:
        rapidas = ["Sacar foto del protocolo", "Lo tiene calidad"]
    elif not fotos:
        rapidas = ["Sacar foto del avance"]
    return PropuestaAgente(
        avances=[
            AvanceAgente(
                iwp=tarea.codigo,
                sub_etapa=sub.orden,
                avance=float(avance),
                confianza=float(confianza),
                documento_presente=False,
                explicacion=explicacion,
            )
        ],
        evidencia_faltante=falta,
        causa_no_avance=None,
        alternativas=[],
        mensaje=" ".join(partes),
        respuestas_rapidas=rapidas,
    )
