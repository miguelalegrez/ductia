"""Spanish regulatory calculations (RITE BOE-A-2007-15820 & CTE DB-HE) — pure stdlib."""

import math
from dataclasses import dataclass
from enum import StrEnum

from ductia.shared.errors import CadValidationError


# NOTE(learning-es): Zonas climáticas de invierno de España según CTE DB-HE (A = costa sur/Canarias,
# E = zonas de alta montaña/Burgos/Ávila). Los valores de carga específica son referencias
# conservadoras de prediseño hasta introducir cerramientos U detallados (UNE-EN 12831-1).
class CteClimateZone(StrEnum):
    """Spanish CTE DB-HE winter climate severity zones."""

    A = "A"
    B = "B"
    C = "C"
    D = "D"
    E = "E"

    @property
    def predesign_heating_w_m2(self) -> float:
        """Conservative pre-design heating load benchmark (W/m²)."""
        return {
            CteClimateZone.A: 35.0,
            CteClimateZone.B: 45.0,
            CteClimateZone.C: 55.0,
            CteClimateZone.D: 65.0,
            CteClimateZone.E: 75.0,
        }[self]

    @property
    def predesign_cooling_w_m2(self) -> float:
        """Conservative pre-design sensible cooling load benchmark (W/m²)."""
        return {
            CteClimateZone.A: 60.0,
            CteClimateZone.B: 55.0,
            CteClimateZone.C: 50.0,
            CteClimateZone.D: 45.0,
            CteClimateZone.E: 40.0,
        }[self]


class ComplianceStatus(StrEnum):
    """Traffic-light status for deterministic regulatory checks."""

    OK = "ok"
    WARNING = "warning"
    ALERT = "alert"


@dataclass(frozen=True)
class NormativeCheck:
    """Auditable Spanish regulation compliance finding with explicit BOE citation."""

    code: str
    title: str
    status: ComplianceStatus
    reference: str
    detail: str


def compute_dew_point_c(temp_c: float, relative_humidity_pct: float) -> float:
    """Compute indoor dew point temperature [°C] using the Magnus-Tetens formula."""
    if not (1.0 <= relative_humidity_pct <= 100.0):
        raise CadValidationError("relative_humidity_pct must be between 1 and 100.")
    a = 17.625
    b = 243.04
    gamma = (a * temp_c) / (b + temp_c) + math.log(relative_humidity_pct / 100.0)
    return round((b * gamma) / (a - gamma), 2)


def evaluate_rite_compliance(
    *,
    summer_ambient_c: float,
    summer_rh_pct: float,
    summer_supply_water_c: float,
    winter_ambient_c: float,
    total_heating_w: float,
    total_cooling_w: float,
    max_circuit_area_m2: float,
    total_circuits: int,
) -> tuple[float, tuple[NormativeCheck, ...]]:
    """Run deterministic RITE (RD 1027/2007 consolidated) compliance checks."""
    dew_point_c = compute_dew_point_c(summer_ambient_c, summer_rh_pct)
    margin_c = round(summer_supply_water_c - dew_point_c, 2)

    if margin_c <= 0.0:
        condensation_status = ComplianceStatus.ALERT
        condensation_detail = (
            f"Riesgo directo de condensación: agua de impulsión ({summer_supply_water_c:.1f} °C) "
            f"≤ punto de rocío ({dew_point_c:.2f} °C a {summer_ambient_c:.1f} °C / "
            f"{summer_rh_pct:.0f} % HR). Subir impulsión o reducir HR con deshumidificación."
        )
    elif margin_c < 1.5:
        condensation_status = ComplianceStatus.WARNING
        condensation_detail = (
            f"Margen estrecho ({margin_c:.2f} K): impulsión {summer_supply_water_c:.1f} °C "
            f"frente a rocío {dew_point_c:.2f} °C ({summer_ambient_c:.1f} °C / "
            f"{summer_rh_pct:.0f} % HR). Sonda de rocío + deshumidificador por planta (HR ≤ 53 %)."
        )
    else:
        condensation_status = ComplianceStatus.OK
        condensation_detail = (
            f"Margen seguro ({margin_c:.2f} K): impulsión {summer_supply_water_c:.1f} °C > "
            f"rocío {dew_point_c:.2f} °C. Mantener control de punto de rocío activo."
        )

    peak_kw = round(max(total_heating_w, total_cooling_w) / 1000.0, 2)
    if peak_kw > 70.0:
        doc_status = ComplianceStatus.WARNING
        doc_detail = (
            f"Potencia térmica pico {peak_kw:.2f} kW (> 70 kW): requiere Proyecto Técnico "
            "firmado por técnico titulado competente (RITE art. 15.1 a)."
        )
    elif peak_kw >= 5.0:
        doc_status = ComplianceStatus.OK
        doc_detail = (
            f"Potencia térmica pico {peak_kw:.2f} kW (5–70 kW): requiere Memoria Técnica de diseño "
            "(RITE art. 15.1 b y art. 17)."
        )
    else:
        doc_status = ComplianceStatus.OK
        doc_detail = (
            f"Potencia térmica pico {peak_kw:.2f} kW (< 5 kW): "
            "exenta de proyecto/memoria RITE art. 15."
        )

    balancing_status = (
        ComplianceStatus.OK if max_circuit_area_m2 <= 12.0 else ComplianceStatus.ALERT
    )
    balancing_detail = (
        f"{total_circuits} vía(s) hidráulica(s); máxima superficie activa por vía "
        f"{max_circuit_area_m2:.2f} m² (límite RKS ≤ 12,0 m²/vía). "
        "Instalar caudalímetro/detentor por vía en colector."
    )

    checks = (
        NormativeCheck(
            code="RITE-CONDENSATION",
            title="Control de punto de rocío y condensaciones",
            status=condensation_status,
            reference="RITE IT 1.1.4.1.2 (Tabla 1.4.1.1) + fórmula de Magnus",
            detail=condensation_detail,
        ),
        NormativeCheck(
            code="RITE-COMFORT",
            title="Condiciones interiores de cálculo",
            status=ComplianceStatus.OK,
            reference="RITE IT 1.1.4.1.2 (Tabla 1.4.1.1)",
            detail=(
                f"Diseño {winter_ambient_c:.1f} °C invierno / {summer_ambient_c:.1f} °C verano / "
                f"{summer_rh_pct:.0f} % HR (criterio conservador RKS dentro de rangos RITE)."
            ),
        ),
        NormativeCheck(
            code="RITE-INSULATION",
            title="Aislamiento térmico de tuberías en falso techo",
            status=ComplianceStatus.WARNING,
            reference="RITE IT 1.2.4.2.1 (Tablas 1.2.4.2.1 y 1.2.4.2.3)",
            detail=(
                "Tubería multicapa Ø20 (D ≤ 35 mm) en servicio calor/frío en falso techo: "
                "espesor mín. 25 mm (λ 0,040 W/mK) + barrera de vapor (> 50 MPa·m²·s/g)."
            ),
        ),
        NormativeCheck(
            code="RITE-BALANCING",
            title="Equilibrado hidráulico y regulación por estancia",
            status=balancing_status,
            reference="RITE IT 1.2.4.2.7 ap. 2 + IT 1.2.4.3.1",
            detail=balancing_detail,
        ),
        NormativeCheck(
            code="RITE-DOCS",
            title="Documentación administrativa exigible",
            status=doc_status,
            reference="RITE Art. 15 (RD 1027/2007 consolidado)",
            detail=doc_detail,
        ),
    )
    return dew_point_c, checks
