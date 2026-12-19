"""Validación del JWT de Supabase Auth en cada request (RF-AUT, tarea 2.2).

Supabase firma los tokens con ES256 y publica las claves públicas en
{SUPABASE_URL}/auth/v1/.well-known/jwks.json. Los proyectos con firma HS256
heredada se validan con SUPABASE_JWT_SECRET.
"""

from functools import lru_cache
from typing import Annotated, Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from app.config import get_settings

ALGORITMOS_ASIMETRICOS = ("ES256", "RS256")


class TokenInvalido(Exception):
    pass


class VerificadorJWT:
    def __init__(
        self,
        issuer: str,
        jwks_url: str | None = None,
        secreto_hs256: str | None = None,
        clave_publica: Any | None = None,
        audience: str = "authenticated",
    ) -> None:
        self.issuer = issuer
        self.audience = audience
        self.secreto_hs256 = secreto_hs256
        # Las pruebas pasan una clave pública fija en vez de descargar el JWKS.
        self.clave_publica = clave_publica
        self._jwks = PyJWKClient(jwks_url, lifespan=600) if jwks_url else None

    def _clave(self, token: str) -> tuple[Any, list[str]]:
        try:
            alg = jwt.get_unverified_header(token).get("alg")
        except jwt.PyJWTError as error:
            raise TokenInvalido("Encabezado del token ilegible") from error
        if alg == "HS256" and self.secreto_hs256:
            return self.secreto_hs256, ["HS256"]
        if alg in ALGORITMOS_ASIMETRICOS:
            if self.clave_publica is not None:
                return self.clave_publica, [alg]
            if self._jwks is not None:
                try:
                    return self._jwks.get_signing_key_from_jwt(token).key, [alg]
                except jwt.PyJWTError as error:
                    raise TokenInvalido("Clave de firma desconocida") from error
        raise TokenInvalido(f"Algoritmo no permitido: {alg}")

    def verificar(self, token: str) -> dict[str, Any]:
        clave, algoritmos = self._clave(token)
        try:
            return jwt.decode(
                token,
                clave,
                algorithms=algoritmos,
                audience=self.audience,
                issuer=self.issuer,
                options={"require": ["exp", "sub", "iss", "aud"]},
            )
        except jwt.PyJWTError as error:
            raise TokenInvalido(str(error)) from error


@lru_cache
def obtener_verificador() -> VerificadorJWT:
    settings = get_settings()
    base = settings.supabase_url.rstrip("/")
    return VerificadorJWT(
        issuer=settings.supabase_jwt_issuer or f"{base}/auth/v1",
        jwks_url=f"{base}/auth/v1/.well-known/jwks.json",
        secreto_hs256=settings.supabase_jwt_secret,
    )


_bearer = HTTPBearer(auto_error=False)


def claims_actuales(
    credenciales: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    verificador: Annotated[VerificadorJWT, Depends(obtener_verificador)],
) -> dict[str, Any]:
    """Claims del token de la request. Token ausente, vencido o alterado: 401."""
    if credenciales is None:
        raise _no_autenticado("Falta el token de sesión")
    try:
        return verificador.verificar(credenciales.credentials)
    except TokenInvalido as error:
        raise _no_autenticado("Sesión inválida o vencida") from error


def _no_autenticado(detalle: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detalle,
        headers={"WWW-Authenticate": "Bearer"},
    )
