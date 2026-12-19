"""Errores de validación en español y con el campo, para mostrarlos junto a cada campo.

Respuesta 422: {"detail": [{"loc": [...], "campo": "retencion_pct", "tipo": "...",
"mensaje": "Debe ser menor o igual a 100"}]}. En listas, el campo lleva el índice
(por ejemplo "sub_etapas.2.pct_pago").
"""

from decimal import Decimal
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

_MENSAJES = {
    "missing": "Es obligatorio",
    "string_too_short": "No puede quedar vacío",
    "string_too_long": "Máximo {max_length} caracteres",
    "greater_than_equal": "Debe ser mayor o igual a {ge}",
    "less_than_equal": "Debe ser menor o igual a {le}",
    "greater_than": "Debe ser mayor que {gt}",
    "less_than": "Debe ser menor que {lt}",
    "decimal_parsing": "Debe ser un número",
    "decimal_type": "Debe ser un número",
    "float_parsing": "Debe ser un número",
    "int_parsing": "Debe ser un número entero",
    "int_from_float": "Debe ser un número entero",
    "decimal_max_digits": "Número demasiado grande",
    "decimal_max_places": "Máximo {decimal_places} decimales",
    "decimal_whole_digits": "Número demasiado grande",
    "enum": "Valor no permitido",
    "literal_error": "Valor no permitido",
    "date_parsing": "Fecha inválida",
    "date_from_datetime_parsing": "Fecha inválida",
    "date_type": "Fecha inválida",
    "time_parsing": "Hora inválida",
    "time_type": "Hora inválida",
    "bool_parsing": "Debe ser sí o no",
    "list_type": "Debe ser una lista",
    "too_short": "Debe tener al menos {min_length}",
    "json_invalid": "El contenido no es JSON válido",
    "model_attributes_type": "Formato inválido",
    "dict_type": "Formato inválido",
}


def numero_es(valor: Any) -> str:
    """Número para mensajes: 2.50 -> 2,5; 100 -> 100."""
    if isinstance(valor, int | float | Decimal):
        texto = format(Decimal(str(valor)).normalize(), "f")
        return texto.replace(".", ",")
    return str(valor)


def _mensaje(error: dict[str, Any]) -> str:
    plantilla = _MENSAJES.get(error["type"])
    if plantilla:
        contexto = {k: numero_es(v) for k, v in (error.get("ctx") or {}).items()}
        try:
            return plantilla.format(**contexto)
        except (KeyError, IndexError):
            return plantilla
    return str(error.get("msg", "Valor inválido")).removeprefix("Value error, ")


def detalle_campo(loc: list[Any], tipo: str, mensaje: str) -> dict[str, Any]:
    partes = loc[1:] if loc and loc[0] in ("body", "query", "path") else loc
    return {
        "loc": loc,
        "campo": ".".join(str(p) for p in partes),
        "tipo": tipo,
        "mensaje": mensaje,
    }


async def manejar_validacion(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    detalle = [detalle_campo(list(e["loc"]), e["type"], _mensaje(e)) for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": detalle})
