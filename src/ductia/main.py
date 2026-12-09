"""FastAPI application entrypoint and composition root for Ductia."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from ductia.api.plans_router import BetaPlanService, create_plans_router
from ductia.shared.config import Settings, get_settings

_WEB_INDEX_PATH = Path(__file__).resolve().parent / "web" / "index.html"


class HealthResponse(BaseModel):
    """Boundary DTO for service liveness checks."""

    status: str
    service: str
    version: str


# NOTE(learning-es): Composition Root (equivalente a la configuración principal de Spring Boot).
# Aquí ensamblamos adaptadores, servicios y rutas HTTP. Todo el núcleo de negocio permanece
# desacoplado de FastAPI dentro de `modules/cad/` y `modules/radiant/`.
def create_app(
    settings: Settings | None = None,
    plan_service: BetaPlanService | None = None,
) -> FastAPI:
    """Build and wire the Ductia FastAPI application."""
    cfg = settings or get_settings()
    service = plan_service or BetaPlanService()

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

    @application.get("/", response_class=HTMLResponse, include_in_schema=False)
    def beta_web_ui() -> HTMLResponse:
        return HTMLResponse(_WEB_INDEX_PATH.read_text(encoding="utf-8"))

    application.include_router(create_plans_router(service))
    return application


app = create_app()
