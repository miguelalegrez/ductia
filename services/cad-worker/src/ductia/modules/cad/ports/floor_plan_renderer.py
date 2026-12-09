"""Outbound port contract for rendering visual floor plan previews."""

from typing import Protocol

from ductia.modules.cad.domain.models import FloorPlan
from ductia.modules.cad.domain.overlay import CadOverlay


class FloorPlanRenderer(Protocol):
    """Port implemented by visual renderers (e.g. SVG) for base + overlaid previews."""

    def render_svg(
        self,
        floor_plan: FloorPlan,
        overlay: CadOverlay | None = None,
    ) -> str:
        """Produce an interactive SVG markup string showing base architecture and overlay."""
        ...
