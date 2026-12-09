"""Unit tests for radiant ceiling domain rules, lab curves, RITE checks, and hexagonal purity."""

import ast
from pathlib import Path

import pytest

from ductia.modules.radiant.domain import (
    PANEL_CATALOG,
    ComplianceStatus,
    PanelType,
    ProjectFacts,
    compute_dew_point_c,
    evaluate_rite_compliance,
)
from ductia.shared.errors import CadValidationError

FORBIDDEN_DOMAIN_IMPORTS = {
    "fastapi",
    "pydantic",
    "pydantic_settings",
    "sqlalchemy",
    "ezdxf",
    "shapely",
    "openai",
    "anthropic",
}


class TestPanelCatalogLabCurves:
    def test_gypsum_panel_matches_certified_en14037_en14240_points(self) -> None:
        spec = PANEL_CATALOG[PanelType.GYPSUM_2000]

        # Standard RKS conditions: water 40/37 (38.5 C) vs 22 C -> dT = 16.5 K => 71.1 W/m2
        assert spec.heating_w_per_m2(38.5, 22.0) == pytest.approx(71.1, abs=0.2)
        # Summer: water 13/15 (14 C) vs 23 C -> dTheta = 9.0 K => 52.9 W/m2
        assert spec.cooling_w_per_m2(14.0, 23.0) == pytest.approx(52.9, abs=0.2)

    def test_aluminum_600_matches_certified_points(self) -> None:
        spec = PANEL_CATALOG[PanelType.ALU_600]

        assert spec.heating_w_per_m2(38.5, 22.0) == pytest.approx(69.1, abs=0.2)
        assert spec.cooling_w_per_m2(14.0, 23.0) == pytest.approx(43.5, abs=0.2)
        assert spec.pressure_drop_pa(20.0) > 0.0


class TestRiteRegulationsAndDewPoint:
    def test_magnus_dew_point_matches_reference_values(self) -> None:
        # 23 C / 50% RH -> ~12.02 C; 23 C / 60% RH -> ~14.8 C
        assert compute_dew_point_c(23.0, 50.0) == pytest.approx(12.02, abs=0.1)
        assert compute_dew_point_c(23.0, 60.0) == pytest.approx(14.82, abs=0.1)

    def test_condensation_alert_when_supply_water_below_dew_point(self) -> None:
        _, checks = evaluate_rite_compliance(
            summer_ambient_c=23.0,
            summer_rh_pct=60.0,
            summer_supply_water_c=13.0,
            winter_ambient_c=22.0,
            total_heating_w=8500.0,
            total_cooling_w=6000.0,
            max_circuit_area_m2=10.8,
            total_circuits=6,
        )
        by_code = {c.code: c for c in checks}
        assert by_code["RITE-CONDENSATION"].status is ComplianceStatus.ALERT
        assert "Memoria Técnica" in by_code["RITE-DOCS"].detail

    def test_project_facts_rejects_out_of_range_connection_gap(self) -> None:
        with pytest.raises(CadValidationError):
            ProjectFacts(connection_gap_m=0.10)
        with pytest.raises(CadValidationError):
            ProjectFacts(connection_gap_m=0.45)


def test_paired_columns_solver_uses_back_to_back_and_verified_connection_strip() -> None:
    """Verify I00 rule: columns pair back-to-back (0 mm) with verified 150-300 mm fitting strip."""
    from ductia.modules.cad.domain import Point2D, Room
    from ductia.modules.radiant.adapters.outbound.geometry.shapely_panel_solver import (
        ShapelyColumnPanelSolver,
    )

    # 5.20 m x 4.00 m room fits 4 columns of 1.20 m = 4.80 m + 2 strips of 0.20 m (back-to-back!)
    room = Room(
        id="r1",
        name="SALON",
        layer="A-ROOM",
        area_m2=20.8,
        perimeter_m=18.4,
        vertices_count=4,
        polygon_m=(
            Point2D(0.0, 0.0),
            Point2D(5.2, 0.0),
            Point2D(5.2, 4.0),
            Point2D(0.0, 4.0),
        ),
    )
    panels, strips, _ = ShapelyColumnPanelSolver().solve_room_layout(
        room,
        is_bathroom=False,
        facts=ProjectFacts(connection_gap_m=0.17, max_active_ratio=0.70),
        window_segments_m=(),
        luminaire_points_m=(),
    )

    assert len(panels) > 0
    assert len(strips) >= 1
    assert all(0.17 <= s.gap_m <= 0.30 for s in strips)
    assert all(p.outlet_side in {"left", "right", "top", "bottom"} for p in panels)


def test_domain_packages_have_zero_framework_or_cad_imports() -> None:
    """Enforce GEMINI.md Rule #1: domain/ must remain 100% Python stdlib."""
    domain_dirs = [
        Path("src/ductia/modules/cad/domain"),
        Path("src/ductia/modules/radiant/domain"),
    ]
    for ddir in domain_dirs:
        for py_file in ddir.glob("*.py"):
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        assert top not in FORBIDDEN_DOMAIN_IMPORTS, (
                            f"Forbidden import '{top}' in {py_file}"
                        )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top = node.module.split(".")[0]
                    assert top not in FORBIDDEN_DOMAIN_IMPORTS, (
                        f"Forbidden import '{top}' in {py_file}"
                    )
