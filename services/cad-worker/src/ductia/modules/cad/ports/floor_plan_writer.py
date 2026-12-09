"""Outbound port contract for exporting clean layered DXF files."""

from typing import Protocol

from ductia.modules.cad.domain.models import CadUnits
from ductia.modules.cad.domain.overlay import CadOverlay


class FloorPlanWriter(Protocol):
    """Port implemented by CAD writers to generate new DXF files (never mutating originals)."""

    def export_overlay_bytes(
        self,
        overlay: CadOverlay,
        target_units: CadUnits,
    ) -> bytes:
        """Render a CadOverlay into valid DXF bytes in the target drawing units."""
        ...
