"""Outbound geometric solver port for radiant ceiling panel layout."""

from typing import Protocol

from ductia.modules.cad.domain.models import Point2D, Room, Segment2D
from ductia.modules.radiant.domain.models import PlacedPanel, ProjectFacts, RevisionMarker


class PanelLayoutSolver(Protocol):
    """Port implemented by geometric adapters (e.g. Shapely) to place panels inside a room."""

    def solve_room_layout(
        self,
        room: Room,
        *,
        is_bathroom: bool,
        facts: ProjectFacts,
        window_segments_m: tuple[Segment2D, ...],
        luminaire_points_m: tuple[Point2D, ...],
    ) -> tuple[list[PlacedPanel], list[RevisionMarker]]:
        """Return placed panels and any revision flags for a single room polygon."""
        ...
