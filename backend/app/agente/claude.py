"""Agente con Claude: interpreta el reporte con salida estructurada (design.md decisión 1).

Una sola llamada por reporte con `output_config.format` (JSON Schema): el modelo devuelve la
propuesta y el código la valida y la guarda. El contexto no lleva precios ni montos.
"""

from __future__ import annotations

import base64
import time
from collections.abc import Iterator
from typing import Any

import anthropic

from app.agente.contexto import Contexto, contexto_para_el_modelo
from app.agente.propuesta import ESQUEMA, PropuestaAgente
from app.config import Settings

SISTEMA = """Eres el agente de terreno de una constructora de montaje industrial en Chile. \
Recibes el reporte de un capataz (texto y fotos) y propones el avance físico de las tareas de \
su cuadrilla. Oficina técnica revisa lo que propones antes de que cuente.

Cómo trabajar:
- Usa solo los IWP y sub-etapas del contexto. El avance es el ACUMULADO de la sub-etapa, de 0 a \
1, y nunca menor que el avance actual. Si el reporte no trae avance nuevo, no propongas avances.
- La confianza baja de 0,85 cuando la foto no permite contar o comprobar lo que dice el texto, \
cuando no hay foto y la sub-etapa la exige, o cuando el texto es ambiguo. Si es baja, pide otra \
foto en el mensaje.
- documento_presente es true solo si el reporte trae el documento exigido (por ejemplo, la foto \
del protocolo firmado). Si falta, ponlo en evidencia_faltante y pídelo en el mensaje con \
respuestas rápidas como "Sacar foto del protocolo" y "Lo tiene calidad".
- Si la cuadrilla no pudo avanzar, pon la causa con su código del catálogo y propone 2 o 3 IWP \
de la cuadrilla con avance pendiente que no dependan de lo que falta (por ejemplo, con lluvia o \
viento, nada que use grúa).
- El mensaje va al capataz por chat: español de Chile, breve, cordial y concreto. Nombra la \
tarea, la sub-etapa y el avance físico. Nunca hables de montos, precios, pagos ni del estado de \
pago: el capataz no ve esa información.
- Si el reporte no tiene que ver con las tareas, responde amable sin proponer avances."""


def _contenido(texto: str, fotos: list[tuple[bytes, str]], ctx: Contexto) -> list[dict[str, Any]]:
    bloques: list[dict[str, Any]] = [
        {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": tipo,
                "data": base64.standard_b64encode(datos).decode("ascii"),
            },
        }
        for datos, tipo in fotos
    ]
    bloques.append(
        {
            "type": "text",
            "text": (
                f"<contexto>\n{contexto_para_el_modelo(ctx)}\n</contexto>\n\n"
                f'<reporte fotos="{len(fotos)}">\n{texto or "(sin texto)"}\n</reporte>'
            ),
        }
    )
    return bloques


class ErrorAgente(Exception):
    pass


def proponer(
    texto: str, fotos: list[tuple[bytes, str]], ctx: Contexto, settings: Settings
) -> Iterator[dict[str, Any]]:
    """Emite latidos mientras el modelo piensa y al final `{"tipo": "propuesta", ...}`."""
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    ultimo = time.monotonic()
    try:
        with client.beta.messages.stream(
            model=settings.anthropic_model,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={
                "effort": settings.anthropic_effort,
                "format": {"type": "json_schema", "schema": ESQUEMA},
            },
            system=SISTEMA,
            messages=[{"role": "user", "content": _contenido(texto, fotos, ctx)}],
        ) as stream:
            for _evento in stream:
                if time.monotonic() - ultimo > 2:
                    ultimo = time.monotonic()
                    yield {"tipo": "latido"}
            final = stream.get_final_message()
    except anthropic.APIConnectionError as error:
        raise ErrorAgente("No pude conectarme con Claude. Intenta de nuevo.") from error
    except anthropic.RateLimitError as error:
        raise ErrorAgente("Claude está ocupado. Intenta en un minuto.") from error
    except anthropic.APIStatusError as error:
        raise ErrorAgente(f"Claude respondió con un error ({error.status_code}).") from error

    if final.stop_reason == "refusal":
        raise ErrorAgente("Claude no pudo procesar este reporte.")
    if final.stop_reason == "max_tokens":
        raise ErrorAgente("La respuesta de Claude quedó incompleta.")
    texto_json = next((b.text for b in final.content if b.type == "text"), None)
    if texto_json is None:
        raise ErrorAgente("Claude no devolvió una propuesta.")
    yield {"tipo": "propuesta", "propuesta": PropuestaAgente.model_validate_json(texto_json)}
