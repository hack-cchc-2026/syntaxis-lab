"""RUT chileno: dígito verificador y formato (RF-MAN-01, tarea 1.3 de add-master-data)."""

import re

_FORMATO = re.compile(r"^(\d{1,8})-?([\dK])$")


def digito_verificador(cuerpo: int) -> str:
    """Módulo 11 con factores 2 a 7; 11 da 0 y 10 da K."""
    suma, factor = 0, 2
    for digito in reversed(str(cuerpo)):
        suma += int(digito) * factor
        factor = 2 if factor == 7 else factor + 1
    resto = 11 - suma % 11
    return {11: "0", 10: "K"}.get(resto, str(resto))


def normalizar_rut(texto: str) -> str:
    """Devuelve el RUT como 12345678-5 o lanza ValueError("RUT inválido").

    Acepta puntos, espacios, guion opcional y k minúscula.
    """
    limpio = re.sub(r"[.\s]", "", texto or "").upper()
    coincide = _FORMATO.match(limpio)
    if not coincide:
        raise ValueError("RUT inválido")
    cuerpo, dv = int(coincide.group(1)), coincide.group(2)
    if cuerpo == 0 or digito_verificador(cuerpo) != dv:
        raise ValueError("RUT inválido")
    return f"{cuerpo}-{dv}"
