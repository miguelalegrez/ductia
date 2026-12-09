"""Outbound port contract for reading CAD floor plans into domain models."""

from pathlib import Path
from typing import Protocol

from ductia.modules.cad.domain.models import (
    CadUnits,
    DxfSecurityLimits,
    FloorPlan,
    LayerMapping,
)


# NOTE(learning-es): typing.Protocol equivale a una `interface` de Java, pero con tipado
# estructural (duck typing estático): el adaptador EzdxfFloorPlanReader NO necesita
# heredar de esta clase; basta con que implemente un método con la misma firma exacta.
# Así `application/` depende solo de este contrato y nunca importa `ezdxf` ni `shapely`.
class FloorPlanReader(Protocol):
    """Port implemented by CAD adapters to parse floor plans into pure domain models."""

    def read_from_path(
        self,
        path: Path,
        limits: DxfSecurityLimits,
        units_override: CadUnits | None = None,
        layer_mapping: LayerMapping | None = None,
    ) -> FloorPlan:
        """Read and validate a CAD file from disk, returning an aggregated FloorPlan."""
        ...
