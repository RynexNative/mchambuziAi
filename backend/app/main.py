"""FastAPI app factory: `uvicorn app.main:create_app --factory`."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.router import api_router
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging


def add_cors(app: FastAPI, origins: list[str]) -> None:
    """Allow the frontend origin(s) to call the API from the browser."""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the API application."""
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    app = FastAPI(title="Mchambuzi AI API", version=__version__)
    add_cors(app, settings.cors_origins)
    app.include_router(api_router)
    return app
