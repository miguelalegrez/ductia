"""Integration tests for EzdxfFloorPlanReader and EzdxfFloorPlanWriter using synthetic DXFs."""

import io
from pathlib import Path

import ezdxf
import pytest

from ductia.modules.cad.adapters.outbound.cad.ezdxf_reader import EzdxfFloorPlanReader
from ductia.modules.cad.adapters.outbound.cad.ezdxf_writer import EzdxfFloorPlanWriter
from ductia.modules.cad.domain import (
    CadOverlay,
    CadUnits,
    DxfSecurityLimits,
    OverlayCircle,
    OverlayLayerSpec,
    OverlayRect,
    OverlayText,
)
from ductia.shared.errors import CadValidationError


def _create_explicit_rooms_dxf(path: Path) -> None:
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 6  # meters
    msp = doc.modelspace()
    doc.layers.add("A-ROOM")
    doc.layers.add("A-ANNO")
    doc.layers.add("XREF_ARCH|WALL")

    msp.add_lwpolyline([(0, 0), (5, 0), (5, 4), (0, 4)], close=True, dxfattribs={"layer": "A-ROOM"})
    msp.add_text("SALON", dxfattribs={"layer": "A-ANNO", "insert": (2.5, 2.0)})

    msp.add_lwpolyline([(5, 0), (8, 0), (8, 4), (5, 4)], close=True, dxfattribs={"layer": "A-ROOM"})
    msp.add_text("BANO 1", dxfattribs={"layer": "A-ANNO", "insert": (6.5, 2.0)})
    doc.saveas(path)


def _create_double_wall_dxf(path: Path) -> None:
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4  # deliberately declare mm while coordinates are meters
    msp = doc.modelspace()
    doc.layers.add("A-WALL")
    doc.layers.add("A-ANNO")

    # Outer double-line rectangle (0..6 x 0..4) with 0.20 m wall cavity
    for off in (-0.1, 0.1):
        msp.add_line((0, off), (6, off), dxfattribs={"layer": "A-WALL"})
        msp.add_line((0, 4 + off), (6, 4 + off), dxfattribs={"layer": "A-WALL"})
        msp.add_line((off, 0), (off, 4), dxfattribs={"layer": "A-WALL"})
        msp.add_line((6 + off, 0), (6 + off, 4), dxfattribs={"layer": "A-WALL"})
    msp.add_text("LIVING", dxfattribs={"layer": "A-ANNO", "insert": (3.0, 2.0)})
    doc.saveas(path)


def test_reader_extracts_explicit_rooms_and_detects_xref(tmp_path: Path) -> None:
    dxf_path = tmp_path / "explicit.dxf"
    _create_explicit_rooms_dxf(dxf_path)

    plan = EzdxfFloorPlanReader().read_from_path(dxf_path, DxfSecurityLimits())

    assert plan.declared_units is CadUnits.METERS
    assert plan.effective_units is CadUnits.METERS
    assert plan.is_scale_confirmed is True
    assert plan.room_count == 2
    assert plan.total_area_m2 == pytest.approx(32.0)
    assert {r.name for r in plan.rooms} == {"SALON", "BANO 1"}
    assert "XREF_ARCH|WALL" in plan.xref_layers


def test_reader_polygonizes_double_walls_and_flags_unit_mismatch(tmp_path: Path) -> None:
    dxf_path = tmp_path / "walls.dxf"
    _create_double_wall_dxf(dxf_path)

    plan = EzdxfFloorPlanReader().read_from_path(dxf_path, DxfSecurityLimits())

    assert plan.declared_units is CadUnits.MILLIMETERS
    assert plan.effective_units is CadUnits.METERS
    assert plan.is_scale_confirmed is False
    assert plan.room_count == 1
    assert plan.rooms[0].name == "LIVING"
    # Interior clear dimensions: 5.8 x 3.8 = 22.04 m2
    assert plan.rooms[0].area_m2 == pytest.approx(22.04, abs=0.05)


def test_reader_recovers_malformed_r12_lwpolyline_dxf(tmp_path: Path) -> None:
    malformed = (
        "0\nSECTION\n2\nHEADER\n9\n$ACADVER\n1\nAC1009\n9\n$INSUNITS\n70\n6\n0\nENDSEC\n"
        "0\nSECTION\n2\nENTITIES\n"
        "0\nLWPOLYLINE\n8\nA-ROOM\n90\n4\n70\n1\n"
        "10\n0\n20\n0\n10\n4\n20\n0\n10\n4\n20\n3\n10\n0\n20\n3\n"
        "0\nTEXT\n8\nA-ANNO\n10\n2\n20\n1.5\n30\n0\n40\n0.2\n1\nDESPACHO\n"
        "0\nENDSEC\n0\nEOF\n"
    )
    dxf_path = tmp_path / "r12_dirty.dxf"
    dxf_path.write_text(malformed, encoding="utf-8")

    plan = EzdxfFloorPlanReader().read_from_path(dxf_path, DxfSecurityLimits())

    assert plan.room_count == 1
    assert plan.rooms[0].name == "DESPACHO"
    assert plan.rooms[0].area_m2 == pytest.approx(12.0)
    assert any("Recovered non-standard DXF" in w for w in plan.warnings)


def test_reader_enforces_security_limits(tmp_path: Path) -> None:
    dxf_path = tmp_path / "explicit.dxf"
    _create_explicit_rooms_dxf(dxf_path)

    with pytest.raises(CadValidationError):
        EzdxfFloorPlanReader().read_from_path(
            dxf_path, DxfSecurityLimits(max_file_size_bytes=10, max_entity_count=100)
        )

    with pytest.raises(CadValidationError):
        EzdxfFloorPlanReader().read_from_path(
            dxf_path, DxfSecurityLimits(max_file_size_bytes=10_000_000, max_entity_count=2)
        )


def test_writer_exports_valid_layered_dxf_in_target_units() -> None:
    overlay = CadOverlay(
        layers=(
            OverlayLayerSpec("DUCTIA_PANEL_2000", 30, "#38bdf8"),
            OverlayLayerSpec("DUCTIA_TEXTS", 7, "#ffffff"),
            OverlayLayerSpec("DUCTIA_REVISION", 6, "#e879f9"),
        ),
        rects=(OverlayRect("DUCTIA_PANEL_2000", 1.0, 2.0, 2.2, 4.0, "V1"),),
        texts=(OverlayText("DUCTIA_TEXTS", 1.6, 3.0, "SALON 2.4m2"),),
        circles=(OverlayCircle("DUCTIA_REVISION", 1.6, 3.0, 0.12, "Check luminaire"),),
    )

    dxf_bytes = EzdxfFloorPlanWriter().export_overlay_bytes(
        overlay, target_units=CadUnits.MILLIMETERS
    )
    doc = ezdxf.read(io.StringIO(dxf_bytes.decode("utf-8")))
    msp = doc.modelspace()

    assert doc.header["$INSUNITS"] == 4
    assert "DUCTIA_PANEL_2000" in doc.layers
    polylines = [e for e in msp if e.dxftype() == "LWPOLYLINE"]
    assert len(polylines) == 1
    pts = list(polylines[0].get_points("xy"))
    # Converted cleanly from meters to millimeters (1.0 m -> 1000.0 mm)
    assert pts[0] == pytest.approx((1000.0, 2000.0))
