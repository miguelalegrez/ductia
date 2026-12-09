"""Application use case for deterministic DXF floor plan inspection."""

from pathlib import Path

from ductia.modules.cad.domain.models import (
    CadUnits,
    DxfSecurityLimits,
    FloorPlan,
    LayerMapping,
)
from ductia.modules.cad.ports.floor_plan_reader import FloorPlanReader


# NOTE(learning-es): Caso de uso (capa `application/`). Fíjate en que recibe el puerto
# `FloorPlanReader` por inyección de dependencias en `__init__` (como un @Service de Spring
# recibiendo una interfaz por constructor). Cero imports de FastAPI, ezdxf o shapely aquí.
class InspectFloorPlan:
    """Use case that inspects an untrusted DXF file safely through a FloorPlanReader port."""

    def __init__(
        self,
        reader: FloorPlanReader,
        limits: DxfSecurityLimits | None = None,
    ) -> None:
        self._reader = reader
        self._limits = limits or DxfSecurityLimits()

    def execute(
        self,
        path: Path,
        units_override: CadUnits | None = None,
        layer_mapping: LayerMapping | None = None,
    ) -> FloorPlan:
        """Inspect a DXF floor plan from disk under enforced security limits."""
        return self._reader.read_from_path(
            path=path,
            limits=self._limits,
            units_override=units_override,
            layer_mapping=layer_mapping,
        )
