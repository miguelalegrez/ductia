"""Public domain exports for the radiant HVAC bounded context."""

from ductia.modules.radiant.domain.catalog import PANEL_CATALOG, PanelSpec, PanelType
from ductia.modules.radiant.domain.models import (
    MAX_ACTIVE_AREA_PER_CIRCUIT_M2,
    ConnectionStrip,
    HydraulicCircuit,
    PlacedPanel,
    ProjectFacts,
    RadiantDesignResult,
    RevisionMarker,
    RoomRadiantResult,
)
from ductia.modules.radiant.domain.regulations import (
    ComplianceStatus,
    CteClimateZone,
    NormativeCheck,
    compute_dew_point_c,
    evaluate_rite_compliance,
)

__all__ = [
    "ComplianceStatus",
    "ConnectionStrip",
    "CteClimateZone",
    "HydraulicCircuit",
    "MAX_ACTIVE_AREA_PER_CIRCUIT_M2",
    "NormativeCheck",
    "PANEL_CATALOG",
    "PanelSpec",
    "PanelType",
    "PlacedPanel",
    "ProjectFacts",
    "RadiantDesignResult",
    "RevisionMarker",
    "RoomRadiantResult",
    "compute_dew_point_c",
    "evaluate_rite_compliance",
]
