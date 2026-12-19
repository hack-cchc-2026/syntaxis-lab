"""Cabeceras de la semilla para Supabase Auth con claves nuevas y heredadas (add-auth-roles)."""

from app.seed import cabeceras_admin


def test_clave_secreta_nueva_va_solo_en_apikey() -> None:
    assert cabeceras_admin("sb_secret_abc") == {"apikey": "sb_secret_abc"}


def test_service_role_heredada_va_tambien_como_bearer() -> None:
    assert cabeceras_admin("eyJ.abc.def") == {
        "apikey": "eyJ.abc.def",
        "Authorization": "Bearer eyJ.abc.def",
    }
