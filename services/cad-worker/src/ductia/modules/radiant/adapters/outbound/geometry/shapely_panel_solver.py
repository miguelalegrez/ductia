"""Outbound Shapely geometric optimizer for radiant ceiling panel layout (0 LLM tokens)."""

from shapely.geometry import LineString, Point, Polygon, box

from ductia.modules.cad.domain.models import Point2D, Room, Segment2D
from ductia.modules.radiant.domain.catalog import PANEL_CATALOG, PanelType
from ductia.modules.radiant.domain.models import (
    ConnectionStrip,
    PlacedPanel,
    ProjectFacts,
    RevisionMarker,
)

_LUMINAIRE_CLEARANCE_M = 0.08
_WINDOW_PROXIMITY_M = 0.60


# NOTE(learning-es): Optimizador geométrico determinista basado en `shapely` siguiendo el
# criterio real de obra validado en el plano I00:
# - Columnas emparejadas "espalda con espalda" (0 mm en el lado sin tomas).
# - Franja de conexión hidráulica G (150–300 mm) SOLO entre lados con salida de racor,
#   verificando que TODA columna tenga al menos G libre en su lado de conexión.
# - Margen de 200 mm solo en fachadas exteriores con ventana (no en puertas interiores).
class ShapelyColumnPanelSolver:
    """Deterministic back-to-back paired column solver implementing PanelLayoutSolver."""

    def solve_room_layout(
        self,
        room: Room,
        *,
        is_bathroom: bool,
        facts: ProjectFacts,
        window_segments_m: tuple[Segment2D, ...],
        luminaire_points_m: tuple[Point2D, ...],
        neighbor_polygons_m: tuple[tuple[Point2D, ...], ...] = (),
    ) -> tuple[list[PlacedPanel], list[ConnectionStrip], list[RevisionMarker]]:
        """Optimize panel placement inside a room polygon under real RKS I00 constraints."""
        if len(room.polygon_m) < 3:
            return [], [], []

        room_poly = Polygon([(pt.x, pt.y) for pt in room.polygon_m])
        if not room_poly.is_valid:
            room_poly = room_poly.buffer(0)
        if room_poly.is_empty or not isinstance(room_poly, Polygon):
            return [], [], []

        neighbor_polys = [
            Polygon([(pt.x, pt.y) for pt in pts])
            for pts in neighbor_polygons_m
            if len(pts) >= 3
        ]

        minx, miny, maxx, maxy = room_poly.bounds
        margins = self._compute_exterior_window_margins(
            minx=minx,
            miny=miny,
            maxx=maxx,
            maxy=maxy,
            window_segments_m=window_segments_m,
            window_margin_m=facts.window_margin_m,
            neighbor_polys=neighbor_polys,
        )

        room_luminaires = [
            Point(pt.x, pt.y)
            for pt in luminaire_points_m
            if room_poly.contains(Point(pt.x, pt.y))
        ]
        luminaire_zones = [pt.buffer(_LUMINAIRE_CLEARANCE_M) for pt in room_luminaires]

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

        # Optimize connection strip width within [facts.connection_gap_m, 0.30 m]
        # Prefer wider comfortable strip (e.g. 200-300 mm) when active area is equal.
        base_g = round(facts.connection_gap_m, 3)
        candidate_gaps = sorted(
            {g for g in (base_g, 0.17, 0.20, 0.25, 0.30) if base_g - 1e-6 <= g <= 0.30 + 1e-6}
        )

        best_panels: list[PlacedPanel] = []
        best_strips: list[ConnectionStrip] = []
        best_score: tuple[float, float, int] = (-1.0, 0.0, 0)

        for vertical_columns in (True, False):
            for gap_m in candidate_gaps:
                for phase in (0, 1):
                    # Try small offsets (0, 5, 10, 15, 20 cm) for non-rectangular rooms
                    for offset in (0.0, 0.05, 0.10, 0.15, 0.20):
                        placed, strips = self._pack_paired_columns(
                            room_id=room.id,
                            room_poly=room_poly,
                            bounds=(minx, miny, maxx, maxy),
                            margins=margins,
                            vertical_columns=vertical_columns,
                            phase=phase,
                            gap_m=gap_m,
                            offset=offset,
                            panel_width=panel_width,
                            candidate_types=candidate_types,
                            max_active_area=max_active_area,
                            luminaire_zones=luminaire_zones,
                        )
                        active_area = round(sum(p.area_m2 for p in placed), 4)
                        # Priority: 1) max active m2, 2) wider fitting strip G, 3) fewer panels
                        score = (active_area, gap_m, -len(placed))
                        if score > best_score:
                            best_score = score
                            best_panels = placed
                            best_strips = strips

        revision_markers: list[RevisionMarker] = [
            RevisionMarker(
                x=round(float(lum.x), 4),
                y=round(float(lum.y), 4),
                reason=(
                    f"Ceiling luminaire clearance respected in '{room.name}' "
                    "(verify fixture position)."
                ),
                room_id=room.id,
            )
            for lum in room_luminaires
        ]

        return best_panels, best_strips, revision_markers

    @staticmethod
    def _compute_exterior_window_margins(
        *,
        minx: float,
        miny: float,
        maxx: float,
        maxy: float,
        window_segments_m: tuple[Segment2D, ...],
        window_margin_m: float,
        neighbor_polys: list[Polygon],
    ) -> dict[str, float]:
        """Apply 200 mm window clearance only on exterior walls (not interior door partitions)."""
        margins = {"left": 0.0, "right": 0.0, "bottom": 0.0, "top": 0.0}
        if window_margin_m <= 0.0 or not window_segments_m:
            return margins

        mx = (minx + maxx) / 2.0
        my = (miny + maxy) / 2.0
        side_defs = {
            "left": (LineString([(minx, miny), (minx, maxy)]), Point(minx - 0.45, my)),
            "right": (LineString([(maxx, miny), (maxx, maxy)]), Point(maxx + 0.45, my)),
            "bottom": (LineString([(minx, miny), (maxx, miny)]), Point(mx, miny - 0.45)),
            "top": (LineString([(minx, maxy), (maxx, maxy)]), Point(mx, maxy + 0.45)),
        }

        for side_name, (edge, probe_out) in side_defs.items():
            # If the outward probe lands inside an adjacent room, this wall is an interior partition
            if any(nb.is_valid and nb.contains(probe_out) for nb in neighbor_polys):
                continue
            for seg in window_segments_m:
                wline = LineString([(seg.start.x, seg.start.y), (seg.end.x, seg.end.y)])
                if wline.distance(edge) <= _WINDOW_PROXIMITY_M:
                    margins[side_name] = window_margin_m
                    break

        return margins

    @staticmethod
    def _pack_paired_columns(
        *,
        room_id: str,
        room_poly: Polygon,
        bounds: tuple[float, float, float, float],
        margins: dict[str, float],
        vertical_columns: bool,
        phase: int,
        gap_m: float,
        offset: float,
        panel_width: float,
        candidate_types: tuple[PanelType, ...],
        max_active_area: float,
        luminaire_zones: list[Polygon],
    ) -> tuple[list[PlacedPanel], list[ConnectionStrip]]:
        """Pack columns back-to-back (0 mm) with verified hydraulic connection strip G."""
        minx, miny, maxx, maxy = bounds
        if vertical_columns:
            a_wall_lo, a_wall_hi = minx, maxx
            ml, mh = margins["left"], margins["right"]
            a0, a1 = minx + ml, maxx - mh
            b0, b1 = miny + margins["bottom"], maxy - margins["top"]
        else:
            a_wall_lo, a_wall_hi = miny, maxy
            ml, mh = margins["bottom"], margins["top"]
            a0, a1 = miny + ml, maxy - mh
            b0, b1 = minx + margins["left"], maxx - margins["right"]

        if a1 <= a0 or b1 <= b0:
            return [], []

        # Step 1: Lay out candidate columns alternating outlet side:
        # phase 0: (hi) --G-- (lo) |0| (hi) --G-- (lo)
        # phase 1: wall --G-- (lo) |0| (hi) --G-- (lo)
        raw_cols: list[tuple[float, str]] = []
        a = a0 + offset
        if phase == 1 and offset < 1e-9:
            a += max(0.0, gap_m - ml)

        idx = 0
        while a + panel_width <= a1 + 1e-6:
            if phase == 0:
                side = "hi" if idx % 2 == 0 else "lo"
            else:
                side = "lo" if idx % 2 == 0 else "hi"
            raw_cols.append((a, side))
            # Leave connection gap ONLY after a 'hi' outlet side; back-to-back = 0 mm!
            a += panel_width + (gap_m if side == "hi" else 0.0)
            idx += 1

        # Step 2: Verify EVERY column has >= gap_m clearance on its outlet side
        valid_cols: list[tuple[float, str]] = []
        for j, (col_a, side) in enumerate(raw_cols):
            if side == "hi":
                next_boundary = raw_cols[j + 1][0] if j + 1 < len(raw_cols) else a_wall_hi
                if next_boundary - (col_a + panel_width) < gap_m - 1e-6:
                    continue
            else:
                prev_boundary = raw_cols[j - 1][0] + panel_width if j > 0 else a_wall_lo
                if col_a - prev_boundary < gap_m - 1e-6:
                    continue
            valid_cols.append((col_a, side))

        if not valid_cols:
            return [], []

        placed: list[PlacedPanel] = []
        strips_map: dict[tuple[float, float], tuple[float, float]] = {}
        active_area = 0.0
        poly_prep = room_poly.buffer(1e-4)
        min_step = min(PANEL_CATALOG[pt].length_m for pt in candidate_types)

        for col_a, side in valid_cols:
            outlet_label = (
                ("right" if side == "hi" else "left")
                if vertical_columns
                else ("top" if side == "hi" else "bottom")
            )
            col_b_min: float | None = None
            col_b_max: float | None = None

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
                        rect_box = box(col_a, b, col_a + panel_width, b + plen)
                        coords = (col_a, b, col_a + panel_width, b + plen)
                    else:
                        rect_box = box(b, col_a, b + plen, col_a + panel_width)
                        coords = (b, col_a, b + plen, col_a + panel_width)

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
                            outlet_side=outlet_label,
                        )
                    )
                    active_area += spec.area_m2
                    col_b_min = b if col_b_min is None else min(col_b_min, b)
                    col_b_max = b + plen if col_b_max is None else max(col_b_max, b + plen)
                    b += plen
                    fitted = True
                    break

                if not fitted:
                    b += 0.10

            # Record centerline of this column's hydraulic strip (merged for facing pairs)
            if col_b_min is not None and col_b_max is not None:
                strip_center_a = (
                    round(col_a + panel_width + gap_m / 2.0, 3)
                    if side == "hi"
                    else round(col_a - gap_m / 2.0, 3)
                )
                key = (strip_center_a, gap_m)
                if key in strips_map:
                    prev_lo, prev_hi = strips_map[key]
                    strips_map[key] = (min(prev_lo, col_b_min), max(prev_hi, col_b_max))
                else:
                    strips_map[key] = (col_b_min, col_b_max)

        strips: list[ConnectionStrip] = []
        for (center_a, g_val), (sb0, sb1) in strips_map.items():
            if vertical_columns:
                strips.append(
                    ConnectionStrip(
                        room_id=room_id,
                        x0=round(center_a, 4),
                        y0=round(sb0, 4),
                        x1=round(center_a, 4),
                        y1=round(sb1, 4),
                        gap_m=g_val,
                    )
                )
            else:
                strips.append(
                    ConnectionStrip(
                        room_id=room_id,
                        x0=round(sb0, 4),
                        y0=round(center_a, 4),
                        x1=round(sb1, 4),
                        y1=round(center_a, 4),
                        gap_m=g_val,
                    )
                )

        return placed, strips
