"""Validación del JWT (tarea 2.2, escenario "Token inválido")."""

from datetime import timedelta

import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient

from app.auth import TokenInvalido, VerificadorJWT
from tests.conftest import ISSUER, auth


def test_sin_token_responde_401(cliente: TestClient) -> None:
    respuesta = cliente.get("/me")
    assert respuesta.status_code == 401
    assert respuesta.headers["www-authenticate"] == "Bearer"


def test_token_valido_entra(cliente, firmar, crear_persona) -> None:
    persona = crear_persona("ot@pcs.example", {"PCS": "oficina_tecnica"})
    respuesta = cliente.get("/me", headers=auth(firmar(sub=persona.auth_uid)))
    assert respuesta.status_code == 200
    assert respuesta.json()["persona"]["correo"] == "ot@pcs.example"


def test_token_vencido_responde_401(cliente, firmar, crear_persona) -> None:
    persona = crear_persona("ot@pcs.example", {"PCS": "oficina_tecnica"})
    token = firmar(sub=persona.auth_uid, vence_en=timedelta(seconds=-5))
    assert cliente.get("/me", headers=auth(token)).status_code == 401


def test_token_alterado_responde_401(cliente, firmar, crear_persona) -> None:
    persona = crear_persona("ot@pcs.example", {"PCS": "oficina_tecnica"})
    encabezado, _, firma = firmar(sub=persona.auth_uid).split(".")
    _, cuerpo_ajeno, _ = firmar(sub=persona.auth_uid, role="service_role").split(".")
    alterado = f"{encabezado}.{cuerpo_ajeno}.{firma}"
    assert cliente.get("/me", headers=auth(alterado)).status_code == 401


def test_token_firmado_con_otra_clave_responde_401(cliente, crear_persona) -> None:
    persona = crear_persona("ot@pcs.example", {"PCS": "oficina_tecnica"})
    otra = ec.generate_private_key(ec.SECP256R1())
    token = jwt.encode(
        {"sub": str(persona.auth_uid), "aud": "authenticated", "iss": ISSUER, "exp": 9999999999},
        otra,
        algorithm="ES256",
    )
    assert cliente.get("/me", headers=auth(token)).status_code == 401


def test_audiencia_o_emisor_ajenos_responden_401(cliente, firmar, crear_persona) -> None:
    persona = crear_persona("ot@pcs.example", {"PCS": "oficina_tecnica"})
    for token in (
        firmar(sub=persona.auth_uid, aud="otra-app"),
        firmar(sub=persona.auth_uid, iss="http://otro.supabase/auth/v1"),
    ):
        assert cliente.get("/me", headers=auth(token)).status_code == 401


def test_algoritmo_none_rechazado() -> None:
    token = jwt.encode({"sub": "x", "aud": "authenticated", "iss": ISSUER}, None, algorithm="none")
    verificador = VerificadorJWT(issuer=ISSUER, secreto_hs256="secreto")
    try:
        verificador.verificar(token)
    except TokenInvalido:
        return
    raise AssertionError("aceptó un token sin firma")


def test_hs256_heredado_con_secreto() -> None:
    token = jwt.encode(
        {"sub": "abc", "aud": "authenticated", "iss": ISSUER, "exp": 9999999999},
        "secreto-de-prueba-suficientemente-largo",
        algorithm="HS256",
    )
    verificador = VerificadorJWT(
        issuer=ISSUER, secreto_hs256="secreto-de-prueba-suficientemente-largo"
    )
    assert verificador.verificar(token)["sub"] == "abc"
