"""Pure domain models for radiant ceiling pre-design (Python stdlib only)."""

from dataclasses import dataclass

from ductia.modules.radiant.domain.catalog import PANEL_CATALOG, PanelType
from ductia.modules.radiant.domain.regulations import CteClimateZone, NormativeCheck
from ductia.shared.errors import CadValidationError

MAX_ACTIVE_AREA_PER_CIRCUIT_M2 = 12.0


# NOTE(learning-es): ProjectFacts recoge todos los parámetros técnicos que NO están en el plano DXF
# (zona climática CTE, temperaturas del agua y ambiente, HR, franja de conexión, baños, etc.).
# Si el técnico cambia cualquiera de estos parámetros, se recalcula todo de forma determinista.
@dataclass(frozen=True)
class ProjectFacts:
    """User-confirmed engineering parameters driving the deterministic radiant ceiling design."""

    climate_zone: CteClimateZone = CteClimateZone.C
    winter_supply_c: float = 40.0
    winter_return_c: float = 37.0
    winter_ambient_c: float = 22.0
    summer_supply_c: float = 13.0
    summer_return_c: float = 15.0
    summer_ambient_c: float = 23.0
    summer_rh_pct: float = 50.0
    connection_gap_m: float = 0.15
    window_margin_m: float = 0.20
    min_active_ratio: float = 0.55
    max_active_ratio: float = 0.70
    use_600_for_bathrooms: bool = True
    bathrooms_heating_only: bool = True
    excluded_room_ids: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        if not (0.15 <= self.connection_gap_m <= 0.30):
            raise CadValidationError(
                "connection_gap_m must be between 0.15 m and 0.30 m (RKS rule)."
            )
        if not (0.0 <= self.window_margin_m <= 0.50):
            raise CadValidationError("window_margin_m must be between 0.0 m and 0.50 m.")
        if not (0.30 <= self.min_active_ratio <= self.max_active_ratio <= 0.95):
            raise CadValidationError("Invalid active coverage ratio bounds.")
        if not (10.0 <= self.summer_rh_pct <= 95.0):
            raise CadValidationError("summer_rh_pct must be between 10% and 95%.")

    @property
    def winter_mean_water_c(self) -> float:
        return (self.winter_supply_c + self.winter_return_c) / 2.0

    @property
    def summer_mean_water_c(self) -> float:
        return (self.summer_supply_c + self.summer_return_c) / 2.0


@dataclass(frozen=True)
class PlacedPanel:
    """Single radiant panel positioned in meters in the original drawing coordinate frame."""

    panel_type: PanelType
    x0: float
    y0: float
    x1: float
    y1: float
    circuit_number: int = 0
    outlet_side: str = ""

    @property
    def area_m2(self) -> float:
        return PANEL_CATALOG[self.panel_type].area_m2


@dataclass(frozen=True)
class ConnectionStrip:
    """Hydraulic connection corridor (150-300 mm) between facing panel outlet sides."""

    room_id: str
    x0: float
    y0: float
    x1: float
    y1: float
    gap_m: float


@dataclass(frozen=True)
class RevisionMarker:
    """Visual warning marker placed in DUCTIA_REVISION for technician review."""

    x: float
    y: float
    reason: str
    room_id: str


@dataclass(frozen=True)
class HydraulicCircuit:
    """Hydraulic circuit (vía) grouping up to 12.0 m² of active panels in parallel."""

    circuit_number: int
    room_id: str
    room_name: str
    panel_count: int
    active_area_m2: float
    design_flow_l_min: float
    pressure_drop_pa: float


@dataclass(frozen=True)
class RoomRadiantResult:
    """Deterministic engineering summary for a single room."""

    room_id: str
    room_name: str
    room_area_m2: float
    is_bathroom: bool
    included: bool
    panels: tuple[PlacedPanel, ...]
    circuits: tuple[HydraulicCircuit, ...]
    active_area_m2: float
    active_ratio_pct: float
    heating_power_w: float
    cooling_power_w: float
    estimated_heating_load_w: float
    estimated_cooling_load_w: float
    panel_counts_by_type: dict[str, int]
    connection_strips: tuple[ConnectionStrip, ...] = ()
    notes: tuple[str, ...] = ()

    @property
    def heating_deficit_w(self) -> float:
        return round(max(0.0, self.estimated_heating_load_w - self.heating_power_w), 1)

    @property
    def cooling_deficit_w(self) -> float:
        if self.cooling_power_w == 0.0 and self.is_bathroom:
            return 0.0
        return round(max(0.0, self.estimated_cooling_load_w - self.cooling_power_w), 1)


@dataclass(frozen=True)
class RadiantDesignResult:
    """Complete deterministic output of the radiant ceiling pre-design engine."""

    facts: ProjectFacts
    rooms: tuple[RoomRadiantResult, ...]
    circuits: tuple[HydraulicCircuit, ...]
    revision_markers: tuple[RevisionMarker, ...]
    dew_point_c: float
    normative_checks: tuple[NormativeCheck, ...]
    warnings: tuple[str, ...]

    @property
    def total_conditioned_area_m2(self) -> float:
        return round(sum(r.room_area_m2 for r in self.rooms if r.included), 2)

    @property
    def total_active_area_m2(self) -> float:
        return round(sum(r.active_area_m2 for r in self.rooms if r.included), 2)

    @property
    def global_active_ratio_pct(self) -> float:
        if self.total_conditioned_area_m2 <= 0:
            return 0.0
        return round(100.0 * self.total_active_area_m2 / self.total_conditioned_area_m2, 1)

    @property
    def total_panels(self) -> int:
        return sum(len(r.panels) for r in self.rooms if r.included)

    @property
    def total_heating_w(self) -> float:
        return round(sum(r.heating_power_w for r in self.rooms if r.included), 1)

    @property
    def total_cooling_w(self) -> float:
        return round(sum(r.cooling_power_w for r in self.rooms if r.included), 1)

    @property
    def total_estimated_heating_load_w(self) -> float:
        return round(sum(r.estimated_heating_load_w for r in self.rooms if r.included), 1)

    @property
    def total_estimated_cooling_load_w(self) -> float:
        return round(sum(r.estimated_cooling_load_w for r in self.rooms if r.included), 1)
