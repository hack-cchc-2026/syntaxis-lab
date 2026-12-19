"""Tipos de campo reutilizables en los esquemas de los mantenedores."""

from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, Field, PlainSerializer, StringConstraints

from app.rut import normalizar_rut

# Los Decimal se envían como número en JSON (no como texto) para que la web los use directo.
_COMO_NUMERO = PlainSerializer(float, return_type=float, when_used="json")

Numero = Annotated[Decimal, _COMO_NUMERO]
Porcentaje = Annotated[Decimal, Field(ge=0, le=100, decimal_places=2), _COMO_NUMERO]
Cantidad = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=3), _COMO_NUMERO]
# Hasta 10^13 con centavos: así cada monto se envía exacto como número (double) en JSON.
MONTO_MAXIMO = Decimal("9999999999999.99")
Monto = Annotated[
    Decimal, Field(ge=0, le=MONTO_MAXIMO, max_digits=15, decimal_places=2), _COMO_NUMERO
]


def texto(maximo: int) -> type[str]:
    """Texto obligatorio, sin espacios al borde y con largo máximo."""
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=maximo)]


Codigo = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]
Rut = Annotated[str, AfterValidator(normalizar_rut)]
