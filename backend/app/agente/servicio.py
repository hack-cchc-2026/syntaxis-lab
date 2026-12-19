"""Procesa un reporte: contexto, agente, validación y avances propuestos, con pasos visibles.

`procesar` es un generador de eventos para SSE (`paso`, `latido`, `resultado`, `error`;
design.md decisión 5). Abre su propia sesión porque corre mientras se envía la respuesta.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.agente import claude, simulado
from app.agente.contexto import armar_contexto
from app.agente.propuesta import PropuestaAgente, validar
from app.config import get_settings
from app.db import AbrirSesion
from app.models import (
    AvancePropuesto,
    EstadoAvance,
    EstadoReporte,
    Persona,
    Reporte,
    TipoAdjunto,
)

registro = logging.getLogger(__name__)

TIPOS_IMAGEN = {
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
}

# Lo que el capataz ve del resultado: tareas y avance físico; sin confianza ni ids internos.
CAMPOS_CAPATAZ = ("iwp", "tarea", "sub_etapa_nombre", "avance_anterior", "avance", "a_revision")


def para_capataz(resultado: dict[str, Any] | None) -> dict[str, Any] | None:
    if not resultado:
        return None
    return {
        "avances": [{k: a[k] for k in CAMPOS_CAPATAZ} for a in resultado.get("avances", [])],
        "evidencia_faltante": resultado.get("evidencia_faltante", []),
        "causa_nombre": resultado.get("causa_nombre"),
        "alternativas": resultado.get("alternativas", []),
        "respuestas_rapidas": resultado.get("respuestas_rapidas", []),
    }


def _paso(texto: str) -> dict[str, Any]:
    return {"tipo": "paso", "texto": texto}


def _fotos(reporte: Reporte) -> list[tuple[bytes, str]]:
    base = Path(get_settings().evidencia_dir)
    fotos = []
    for adjunto in reporte.adjuntos:
        if adjunto.tipo != TipoAdjunto.FOTO:
            continue
        ruta = base / adjunto.ruta
        if ruta.is_file() and ruta.suffix in TIPOS_IMAGEN:
            fotos.append((ruta.read_bytes(), TIPOS_IMAGEN[ruta.suffix]))
    return fotos


def procesar(reporte_id: int, abrir: AbrirSesion) -> Iterator[dict[str, Any]]:
    settings = get_settings()
    with abrir() as db:
        reporte = db.get(Reporte, reporte_id)
        if reporte is None:
            yield {"tipo": "error", "mensaje": "El reporte no existe."}
            return
        if reporte.estado == EstadoReporte.PROCESADO:
            yield {
                "tipo": "resultado",
                "mensaje": reporte.respuesta,
                **(para_capataz(reporte.resultado) or {}),
            }
            return

        persona = db.get(Persona, reporte.persona_id)
        assert persona is not None
        ctx = armar_contexto(db, reporte.proyecto_id, persona, reporte.recibido_en)
        if ctx.cuadrilla:
            turno = f", {ctx.turno.lower()}" if ctx.turno else ""
            yield _paso(f"Identifiqué tu cuadrilla: {ctx.cuadrilla}{turno}")
        else:
            yield _paso("No encontré una cuadrilla tuya en este proyecto")
        reporte.cuadrilla_id = ctx.cuadrilla_id
        reporte.turno_id = ctx.turno_id

        fotos = _fotos(reporte)
        texto = reporte.texto or ""
        propuesta: PropuestaAgente | None = None
        modo = "claude" if settings.anthropic_api_key else "simulado"
        try:
            if modo == "claude":
                yield _paso(
                    f"Revisando {len(fotos)} foto{'s' if len(fotos) != 1 else ''} y tu mensaje"
                    if fotos
                    else "Leyendo tu mensaje"
                )
                for evento in claude.proponer(texto, fotos, ctx, settings):
                    if evento["tipo"] == "propuesta":
                        propuesta = evento["propuesta"]
                    else:
                        yield evento
            else:
                propuesta = simulado.proponer(texto, len(fotos), ctx)
        except (claude.ErrorAgente, ValidationError) as error:
            # Respaldo para que terreno nunca quede sin respuesta (design.md, riesgo de latencia).
            registro.warning("Agente con Claude falló en el reporte %s: %s", reporte.id, error)
            yield _paso("Me demoré más de lo normal; revisé con las reglas básicas")
            modo = "simulado"
            propuesta = simulado.proponer(texto, len(fotos), ctx)
        assert propuesta is not None
        if fotos:
            yield _paso(f"Revisé {len(fotos)} foto{'s' if len(fotos) != 1 else ''}")
        yield _paso(f"Comparé con las {len(ctx.tareas)} tareas de tu cuadrilla")

        datos = validar(propuesta, ctx)
        datos["modo"] = modo
        if datos["evidencia_faltante"]:
            yield _paso(
                "Busqué la evidencia que exige la BMP: " + ", ".join(datos["evidencia_faltante"])
            )
        if datos["causa_no_avance"]:
            yield _paso(f"Anoté la causa de no avance: {datos['causa_nombre']}")

        for a in datos["avances"]:
            db.add(
                AvancePropuesto(
                    proyecto_id=reporte.proyecto_id,
                    iwp_id=a["iwp_id"],
                    sub_etapa_orden=a["sub_etapa"],
                    reporte_id=reporte.id,
                    fecha=ctx.fecha,
                    avance=Decimal(a["avance"]),
                    confianza=Decimal(a["confianza"]),
                    documento_presente=a["documento_presente"],
                    explicacion=a["explicacion"],
                    causa_no_avance_id=datos["causa_id"],
                    estado=EstadoAvance.PROPUESTO,
                )
            )
        reporte.resultado = datos
        reporte.respuesta = datos["mensaje"]
        reporte.causa_no_avance_id = datos["causa_id"]
        reporte.estado = EstadoReporte.PROCESADO
        db.commit()
        if datos["avances"]:
            yield _paso("Dejé el avance propuesto para revisión de oficina técnica")
        yield {"tipo": "resultado", "mensaje": datos["mensaje"], **(para_capataz(datos) or {})}
