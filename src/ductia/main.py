"""FastAPI application entrypoint and composition root for Ductia."""

from fastapi import FastAPI
from pydantic import BaseModel

from ductia.shared.config import Settings, get_settings


class HealthResponse(BaseModel):
    """Boundary DTO for service liveness checks."""

    status: str
    service: str
    version: str


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and wire the Ductia FastAPI application."""
    cfg = settings or get_settings()

    application = FastAPI(
        title="Ductia API",
        version=cfg.version,
        description="Automated CAD (.dxf) pre-design engine for Spanish MEP installations.",
    )

    @application.get("/health", response_model=HealthResponse, tags=["system"])
    def health_check() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service=cfg.app_name,
            version=cfg.version,
        )

    return application


app = create_app()
