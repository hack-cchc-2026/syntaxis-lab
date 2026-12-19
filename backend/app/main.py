"""Punto de entrada de la API de EDP 0 HH."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.agente import rutas as agente_rutas
from app.config import get_settings
from app.db import engine
from app.edp import rutas as edp_rutas
from app.errores import manejar_validacion
from app.maestros import bmp, rutas
from app.routers import me


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="EDP 0 HH API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        # La web lee el nombre del archivo del PDF del EDP.
        expose_headers=["Content-Disposition"],
    )

    @app.get("/health", tags=["sistema"])
    def health() -> dict[str, str]:
        """La API está arriba (no revisa la base de datos)."""
        return {"estado": "ok"}

    @app.get("/health/db", tags=["sistema"], response_model=None)
    def health_db() -> dict[str, str] | JSONResponse:
        """La API llega a Postgres."""
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return JSONResponse(status_code=503, content={"estado": "sin_base_de_datos"})
        return {"estado": "ok"}

    app.add_exception_handler(RequestValidationError, manejar_validacion)
    app.include_router(me.router)
    app.include_router(rutas.router)
    app.include_router(bmp.router)
    app.include_router(edp_rutas.router)
    app.include_router(agente_rutas.router)
    return app


app = create_app()
