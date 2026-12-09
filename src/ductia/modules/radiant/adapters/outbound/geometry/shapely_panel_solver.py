"""Outbound Shapely geometric optimizer for radiant ceiling panel layout (0 LLM tokens)."""

from shapely.geometry import LineString, Point, Polygon, box

from ductia.modules.cad.domain.models import Point2D, Room, Segment2D
from ductia.modules.radiant.domain.catalog import PANEL_CATALOG, PanelType
from ductia.modules.radiant.domain.models import PlacedPanel, ProjectFacts, RevisionMarker

_LUMINAIRE_CLEARANCE_M = 0.08
_WINDOW_PROXIMITY_M = 0.60


# NOTE(learning-es): Optimizador geométrico determinista basado en `shapely` (evolución genérica
# del prototipo `rr17_paneles_v2.py` de AUTOCAD TECHO). Prueba orientación vertical y horizontal
# con múltiples desplazamientos por columnas, respetando franja de conexiones (150–300 mm),
# separación a ventanas (200 mm), huecos de luminarias y el tope del 70 % de superficie activa.
class ShapelyColumnPanelSolver:
    """Deterministic column-packing panel solver implementing PanelLayoutSolver."""

    def solve_room_layout(
        self,
        room: Room,
        *,
        is_bathroom: bool,
        facts: ProjectFacts,
        window_segments_m: tuple[Segment2D, ...],
        luminaire_points_m: tuple[Point2D, ...],
    ) -> tuple[list[PlacedPanel], list[RevisionMarker]]:
        """Optimize panel placement inside a room polygon under RKS constraints."""
        if len(room.polygon_m) < 3:
            return [], []

        room_poly = Polygon([(pt.x, pt.y) for pt in room.polygon_m])
        if not room_poly.is_valid:
            room_poly = room_poly.buffer(0)
        if room_poly.is_empty or not isinstance(room_poly, Polygon):
            return [], []

        minx, miny, maxx, maxy = room_poly.bounds

        # Determine which bounding sides have adjacent windows to enforce 200 mm clearance
        margins = self._compute_side_margins(
            minx=minx,
            miny=miny,
            maxx=maxx,
            maxy=maxy,
            window_segments_m=window_segments_m,
            window_margin_m=facts.window_margin_m,
        )

        # Build clearance buffers around ceiling luminaires falling inside this room
        room_luminaires = [
            Point(pt.x, pt.y) for pt in luminaire_points_m if room_poly.contains(Point(pt.x, pt.y))
        ]
        luminaire_zones = [pt.buffer(_LUMINAIRE_CLEARANCE_M) for pt in room_luminaires]

        # Select allowed panel sizes
        if is_bathroom and facts.use_600_for_bathrooms:
            panel_width = 0.6
            candidate_types = (PanelType.ALU_600,)
        else:
            panel_width = 1.2
            candidate_types = (
                PanelType.GYPSUM_2000,
                PanelType.GYPSUM_1000,
                PanelType.GYPSUM_500,
            )

        max_active_area = facts.max_active_ratio * room.area_m2
        pitch = panel_width + facts.connection_gap_m
        offset_steps = 8

        best_panels: list[PlacedPanel] = []
        best_score: tuple[float, int] = (-1.0, 0)

        for vertical_columns in (True, False):
            for step in range(offset_steps):
                offset = (pitch * step) / offset_steps
                placed = self._pack_columns(
                    room_poly=room_poly,
                    minx=minx + margins["left"],
                    miny=miny + margins["bottom"],
                    maxx=maxx - margins["right"],
                    maxy=maxy - margins["top"],
                    vertical_columns=vertical_columns,
                    offset=offset,
                    panel_width=panel_width,
                    connection_gap=facts.connection_gap_m,
                    candidate_types=candidate_types,
                    max_active_area=max_active_area,
                    luminaire_zones=luminaire_zones,
                )
                active_area = sum(p.area_m2 for p in placed)
                # Prefer higher active area, then fewer panels (larger panels = fewer fittings)
                score = (round(active_area, 4), -len(placed))
                if score > best_score:
                    best_score = score
                    best_panels = placed

        revision_markers: list[RevisionMarker] = []
        for lum in room_luminaires:
            revision_markers.append(
                RevisionMarker(
                    x=round(float(lum.x), 4),
                    y=round(float(lum.y), 4),
                    reason=(
                        f"Ceiling luminaire clearance respected in '{room.name}' "
                        "(verify fixture position)."
                    ),
                    room_id=room.id,
                )
            )

        return best_panels, revision_markers

    @staticmethod
    def _compute_side_margins(
        *,
        minx: float,
        miny: float,
        maxx: float,
        maxy: float,
        window_segments_m: tuple[Segment2D, ...],
        window_margin_m: float,
    ) -> dict[str, float]:
        margins = {"left": 0.0, "right": 0.0, "bottom": 0.0, "top": 0.0}
        if window_margin_m <= 0.0 or not window_segments_m:
            return margins

        left_edge = LineString([(minx, miny), (minx, maxy)])
        right_edge = LineString([(maxx, miny), (maxx, maxy)])
        bottom_edge = LineString([(minx, miny), (maxx, miny)])
        top_edge = LineString([(minx, maxy), (maxx, maxy)])

        for seg in window_segments_m:
            wline = LineString([(seg.start.x, seg.start.y), (seg.end.x, seg.end.y)])
            if wline.distance(left_edge) <= _WINDOW_PROXIMITY_M:
                margins["left"] = window_margin_m
            if wline.distance(right_edge) <= _WINDOW_PROXIMITY_M:
                margins["right"] = window_margin_m
            if wline.distance(bottom_edge) <= _WINDOW_PROXIMITY_M:
                margins["bottom"] = window_margin_m
            if wline.distance(top_edge) <= _WINDOW_PROXIMITY_M:
                margins["top"] = window_margin_m
        return margins

    @staticmethod
    def _pack_columns(
        *,
        room_poly: Polygon,
        minx: float,
        miny: float,
        maxx: float,
        maxy: float,
        vertical_columns: bool,
        offset: float,
        panel_width: float,
        connection_gap: float,
        candidate_types: tuple[PanelType, ...],
        max_active_area: float,
        luminaire_zones: list[Polygon],
    ) -> list[PlacedPanel]:
        if maxx <= minx or maxy <= miny:
            return []

        placed: list[PlacedPanel] = []
        active_area = 0.0
        # Slight inward tolerance avoids floating-point rejection on exact polygon borders
        poly_prep = room_poly.buffer(1e-4)

        if vertical_columns:
            a0, a1, b0, b1 = minx, maxx, miny, maxy
        else:
            a0, a1, b0, b1 = miny, maxy, minx, maxx

        a = a0 + offset
        min_step = min(PANEL_CATALOG[pt].length_m for pt in candidate_types)

        while a + panel_width <= a1 + 1e-6:
            b = b0
            while b + min_step <= b1 + 1e-6:
                fitted = False
                for ptype in candidate_types:
                    spec = PANEL_CATALOG[ptype]
                    plen = spec.length_m
                    if b + plen > b1 + 1e-6:
                        continue
                    if active_area + spec.area_m2 > max_active_area + 1e-6:
                        continue

                    if vertical_columns:
                        rect_box = box(a, b, a + panel_width, b + plen)
                        coords = (a, b, a + panel_width, b + plen)
                    else:
                        rect_box = box(b, a, b + plen, a + panel_width)
                        coords = (b, a, b + plen, a + panel_width)

                    if not poly_prep.contains(rect_box):
                        continue
                    if any(rect_box.intersects(lz) for lz in luminaire_zones):
                        continue

                    placed.append(
                        PlacedPanel(
                            panel_type=ptype,
                            x0=round(coords[0], 4),
                            y0=round(coords[1], 4),
                            x1=round(coords[2], 4),
                            y1=round(coords[3], 4),
                        )
                    )
                    active_area += spec.area_m2
                    b += plen
                    fitted = True
                    break

                if not fitted:
                    # Step past obstacle or irregular polygon corner
                    b += 0.10

            a += panel_width + connection_gap

        return placed
