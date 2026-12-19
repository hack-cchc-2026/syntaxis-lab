"""Configuración por variables de entorno (ver backend/.env.example)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Postgres de Supabase local (`supabase start`) por defecto.
    database_url: str = "postgresql+psycopg://postgres:postgres@127.0.0.1:54322/postgres"
    supabase_url: str = "http://127.0.0.1:54321"
    # Emisor de los JWT. Por defecto {supabase_url}/auth/v1; en Docker se fija aparte porque
    # el contenedor llega a Supabase por otra dirección que la que firma los tokens.
    supabase_jwt_issuer: str | None = None
    # Solo para proyectos de Supabase con firma HS256 heredada. Supabase local firma con ES256
    # y la API valida con las claves públicas (JWKS).
    supabase_jwt_secret: str | None = None
    # Solo para la semilla (crea usuarios sintéticos en Supabase Auth). Nunca en la web ni la app.
    # Clave secreta nueva de Supabase (sb_secret_...); la service_role heredada sigue sirviendo.
    supabase_secret_key: str | None = None
    supabase_service_role_key: str | None = None
    # Lista JSON, por ejemplo ["http://localhost:5173"].
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    # Sin key la demo corre en modo simulado (RNF-02).
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-opus-5-5"
    # low, medium, high, xhigh o max. En Opus 5.5 el pensamiento siempre está activo.
    anthropic_effort: str = "medium"
    # Carpeta de las fotos de los reportes (en producción, Supabase Storage).
    evidencia_dir: str = "evidencia"


@lru_cache
def get_settings() -> Settings:
    return Settings()
