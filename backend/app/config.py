"""Configuración por variables de entorno (ver backend/.env.example)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Postgres de Supabase local (`supabase start`) por defecto.
    database_url: str = "postgresql+psycopg://postgres:postgres@127.0.0.1:54322/postgres"
    supabase_url: str = "http://127.0.0.1:54321"
    # Lista JSON, por ejemplo ["http://localhost:5173"].
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    # Sin key la demo corre en modo simulado (RNF-02).
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-opus-5-5"


@lru_cache
def get_settings() -> Settings:
    return Settings()
