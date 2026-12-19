"""Validador de RUT (add-master-data 1.3, RF-MAN-01, escenario "RUT con dígito incorrecto")."""

import pytest

from app.rut import digito_verificador, normalizar_rut


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("11.111.111-1", "11111111-1"),
        ("76000001-9", "76000001-9"),
        ("96.500.100-k", "96500100-K"),
        ("10000013-K", "10000013-K"),
        (" 12.345.678-5 ", "12345678-5"),
        ("123456785", "12345678-5"),
    ],
)
def test_rut_valido_se_normaliza(entrada: str, esperado: str) -> None:
    assert normalizar_rut(entrada) == esperado


@pytest.mark.parametrize(
    "entrada", ["76000001-8", "12.345.678-K", "96500100-1", "abc", "", "0-0", "1234567890-1"]
)
def test_rut_invalido(entrada: str) -> None:
    with pytest.raises(ValueError, match="RUT inválido"):
        normalizar_rut(entrada)


def test_digito_verificador_k_y_cero() -> None:
    assert digito_verificador(96500100) == "K"
    assert digito_verificador(76123456) == "0"
