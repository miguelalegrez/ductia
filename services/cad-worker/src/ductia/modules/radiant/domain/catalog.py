"""Certified radiant ceiling panel catalog and EN 14240 / EN 14037 lab curves (stdlib only)."""

from dataclasses import dataclass
from enum import StrEnum

from ductia.shared.errors import CadValidationError


# NOTE(learning-es): Catálogo puro de paneles radiantes RKS basado en los informes de ensayo
# reales de laboratorio (EN 14240 refrigeración / EN 14037 calefacción).
# Cero números mágicos inventados y cero llamadas a LLMs (0 tokens).
class PanelType(StrEnum):
    """Supported active radiant ceiling panel types."""

    GYPSUM_2000 = "2000x1200"
    GYPSUM_1000 = "1000x1200"
    GYPSUM_500 = "500x1200"
    ALU_600 = "600x600"


@dataclass(frozen=True)
class PanelSpec:
    """Physical dimensions, certified thermal curves, hydraulic parameters, and CAD layer info."""

    panel_type: PanelType
    length_m: float
    width_m: float
    heating_k: float
    heating_n: float
    cooling_k: float
    cooling_n: float
    dp_k: float
    dp_exponent: float
    dxf_layer: str
    aci_color: int
    hex_color: str
    lab_report_ref: str
    dp_estimated: bool = False

    @property
    def area_m2(self) -> float:
        """Return active surface area of a single panel in square meters."""
        return round(self.length_m * self.width_m, 4)

    def heating_w_per_m2(self, mean_water_c: float, ambient_c: float) -> float:
        """Compute specific heating power (W/m² active) via EN 14037 power-law curve."""
        delta_t = mean_water_c - ambient_c
        if delta_t <= 0:
            return 0.0
        return round(self.heating_k * (delta_t**self.heating_n), 2)

    def cooling_w_per_m2(self, mean_water_c: float, ambient_c: float) -> float:
        """Compute specific cooling power (W/m² active) via EN 14240 power-law curve."""
        delta_theta = ambient_c - mean_water_c
        if delta_theta <= 0:
            return 0.0
        return round(self.cooling_k * (delta_theta**self.cooling_n), 2)

    def pressure_drop_pa(self, mass_flow_kg_h: float) -> float:
        """Compute hydraulic pressure drop [Pa] for a single panel given mass flow [kg/h]."""
        if mass_flow_kg_h < 0:
            raise CadValidationError("mass_flow_kg_h must be >= 0.")
        if mass_flow_kg_h == 0:
            return 0.0
        return round(self.dp_k * (mass_flow_kg_h**self.dp_exponent), 1)


PANEL_CATALOG: dict[PanelType, PanelSpec] = {
    PanelType.GYPSUM_2000: PanelSpec(
        panel_type=PanelType.GYPSUM_2000,
        length_m=2.0,
        width_m=1.2,
        heating_k=3.511,
        heating_n=1.073,
        cooling_k=5.114,
        cooling_n=1.063,
        dp_k=246.29504,
        dp_exponent=1.1785,
        dxf_layer="DUCTIA_PANEL_2000",
        aci_color=30,
        hex_color="#38bdf8",
        lab_report_ref="EN 14037 (23.58.KTO.008) / EN 14240 (23.58.KTO.007)",
        dp_estimated=True,
    ),
    PanelType.GYPSUM_1000: PanelSpec(
        panel_type=PanelType.GYPSUM_1000,
        length_m=1.0,
        width_m=1.2,
        heating_k=3.511,
        heating_n=1.073,
        cooling_k=5.114,
        cooling_n=1.063,
        dp_k=246.29504,
        dp_exponent=1.1785,
        dxf_layer="DUCTIA_PANEL_1000",
        aci_color=40,
        hex_color="#22c55e",
        lab_report_ref="EN 14037 (23.58.KTO.008) / EN 14240 (23.58.KTO.007) / Δp 23.58.KTO.011",
    ),
    PanelType.GYPSUM_500: PanelSpec(
        panel_type=PanelType.GYPSUM_500,
        length_m=0.5,
        width_m=1.2,
        heating_k=3.511,
        heating_n=1.073,
        cooling_k=5.114,
        cooling_n=1.063,
        dp_k=108.68854,
        dp_exponent=1.2748,
        dxf_layer="DUCTIA_PANEL_500",
        aci_color=50,
        hex_color="#f59e0b",
        lab_report_ref="EN 14037 (23.58.KTO.008) / EN 14240 (23.58.KTO.007) / Δp 23.58.KTO.011",
    ),
    PanelType.ALU_600: PanelSpec(
        panel_type=PanelType.ALU_600,
        length_m=0.6,
        width_m=0.6,
        heating_k=3.374,
        heating_n=1.077,
        cooling_k=4.057,
        cooling_n=1.080,
        dp_k=24.316,
        dp_exponent=1.475,
        dxf_layer="DUCTIA_PANEL_600",
        aci_color=60,
        hex_color="#a855f7",
        lab_report_ref="EN 14037-5:2016 / EN 14240:2004 / Δp 19.58.EMP.003",
    ),
}
