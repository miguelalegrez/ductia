"""Unit tests for pure CAD domain models, invariants, and security limits."""

import pytest

from ductia.modules.cad.domain import (
    BoundingBox,
    CadUnits,
    DxfSecurityLimits,
    FloorPlan,
    LayerSummary,
    Room,
)
from ductia.shared.errors import CadValidationError


class TestCadUnits:
    @pytest.mark.parametrize(
        ("code", "expected"),
        [
            (None, CadUnits.UNITLESS),
            (0, CadUnits.UNITLESS),
            (4, CadUnits.MILLIMETERS),
            (5, CadUnits.CENTIMETERS),
            (6, CadUnits.METERS),
            (1, CadUnits.OTHER),
            (99, CadUnits.OTHER),
        ],
    )
    def test_from_insunits_maps_standard_dxf_codes(
        self, code: int | None, expected: CadUnits
    ) -> None:
        assert CadUnits.from_insunits(code) is expected

    @pytest.mark.parametrize(
        ("units", "expected_factor"),
        [
            (CadUnits.MILLIMETERS, 0.001),
            (CadUnits.CENTIMETERS, 0.01),
            (CadUnits.METERS, 1.0),
            (CadUnits.UNITLESS, None),
            (CadUnits.OTHER, None),
        ],
    )
    def test_to_meters_factor(self, units: CadUnits, expected_factor: float | None) -> None:
        assert units.to_meters_factor == expected_factor


class TestBoundingBox:
    def test_valid_bounding_box_computes_width_and_height(self) -> None:
        bbox = BoundingBox(min_x=-0.5, min_y=0.0, max_x=12.0, max_y=9.0)

        assert bbox.width == pytest.approx(12.5)
        assert bbox.height == pytest.approx(9.0)

    def test_zero_span_bounding_box_is_allowed(self) -> None:
        bbox = BoundingBox(min_x=2.0, min_y=3.0, max_x=2.0, max_y=3.0)

        assert bbox.width == 0.0
        assert bbox.height == 0.0

    @pytest.mark.parametrize(
        ("min_x", "min_y", "max_x", "max_y"),
        [
            (10.0, 0.0, 5.0, 9.0),
            (0.0, 10.0, 12.0, 5.0),
        ],
    )
    def test_inverted_bounds_raise_validation_error(
        self, min_x: float, min_y: float, max_x: float, max_y: float
    ) -> None:
        with pytest.raises(CadValidationError):
            BoundingBox(min_x=min_x, min_y=min_y, max_x=max_x, max_y=max_y)


class TestRoom:
    def test_valid_room_creation(self) -> None:
        room = Room(
            id="room-1",
            name="KITCHEN",
            layer="A-WALL",
            area_m2=24.71,
            perimeter_m=19.90,
            vertices_count=4,
            labels=("KITCHEN",),
        )

        assert room.name == "KITCHEN"
        assert room.area_m2 == pytest.approx(24.71)

    @pytest.mark.parametrize(
        ("room_id", "name", "area_m2", "perimeter_m", "vertices_count"),
        [
            ("", "KITCHEN", 20.0, 18.0, 4),
            ("   ", "KITCHEN", 20.0, 18.0, 4),
            ("room-1", "", 20.0, 18.0, 4),
            ("room-1", "   ", 20.0, 18.0, 4),
            ("room-1", "KITCHEN", 0.0, 18.0, 4),
            ("room-1", "KITCHEN", -5.0, 18.0, 4),
            ("room-1", "KITCHEN", 20.0, 0.0, 4),
            ("room-1", "KITCHEN", 20.0, -2.0, 4),
            ("room-1", "KITCHEN", 20.0, 18.0, 2),
        ],
    )
    def test_invalid_room_invariants_raise_validation_error(
        self,
        room_id: str,
        name: str,
        area_m2: float,
        perimeter_m: float,
        vertices_count: int,
    ) -> None:
        with pytest.raises(CadValidationError):
            Room(
                id=room_id,
                name=name,
                layer="A-WALL",
                area_m2=area_m2,
                perimeter_m=perimeter_m,
                vertices_count=vertices_count,
            )


class TestFloorPlan:
    def _sample_floor_plan(
        self,
        declared_units: CadUnits = CadUnits.METERS,
        effective_units: CadUnits = CadUnits.METERS,
    ) -> FloorPlan:
        rooms = (
            Room("r1", "KITCHEN", "A-WALL", 24.712, 19.9, 4, ("KITCHEN",)),
            Room("r2", "LIVING", "A-WALL", 35.064, 23.9, 4, ("LIVING",)),
        )
        return FloorPlan(
            source_name="apartment.dxf",
            dxf_version="AC1015",
            declared_units=declared_units,
            effective_units=effective_units,
            total_entities=46,
            layers=(LayerSummary("A-WALL", 16, frozenset({"LINE"})),),
            rooms=rooms,
            texts=("KITCHEN", "LIVING"),
            bounding_box=BoundingBox(0.0, 0.0, 12.0, 9.0),
        )

    def test_aggregates_room_count_and_total_area(self) -> None:
        plan = self._sample_floor_plan()

        assert plan.room_count == 2
        assert plan.total_area_m2 == pytest.approx(59.78)
        assert plan.is_scale_confirmed is True

    def test_scale_is_unconfirmed_when_units_mismatch_or_unitless(self) -> None:
        mismatched = self._sample_floor_plan(
            declared_units=CadUnits.MILLIMETERS,
            effective_units=CadUnits.METERS,
        )
        unitless = self._sample_floor_plan(
            declared_units=CadUnits.UNITLESS,
            effective_units=CadUnits.UNITLESS,
        )

        assert mismatched.is_scale_confirmed is False
        assert unitless.is_scale_confirmed is False


class TestDxfSecurityLimits:
    def test_accepts_valid_file_size_and_entity_count(self) -> None:
        limits = DxfSecurityLimits(max_file_size_bytes=1024, max_entity_count=100)

        limits.validate_file_size(1)
        limits.validate_file_size(1024)
        limits.validate_entity_count(0)
        limits.validate_entity_count(100)

    @pytest.mark.parametrize("size_bytes", [0, -10, 1025])
    def test_rejects_invalid_file_size(self, size_bytes: int) -> None:
        limits = DxfSecurityLimits(max_file_size_bytes=1024, max_entity_count=100)

        with pytest.raises(CadValidationError):
            limits.validate_file_size(size_bytes)

    @pytest.mark.parametrize("entity_count", [-1, 101])
    def test_rejects_invalid_entity_count(self, entity_count: int) -> None:
        limits = DxfSecurityLimits(max_file_size_bytes=1024, max_entity_count=100)

        with pytest.raises(CadValidationError):
            limits.validate_entity_count(entity_count)
