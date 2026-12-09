"""Application use case orchestrating deterministic radiant ceiling pre-design."""

from collections import Counter

from ductia.modules.cad.domain.models import FloorPlan, Room
from ductia.modules.cad.domain.overlay import (
    CadOverlay,
    OverlayCircle,
    OverlayLayerSpec,
    OverlayLine,
    OverlayRect,
    OverlayText,
)
from ductia.modules.radiant.domain.catalog import PANEL_CATALOG, PanelType
from ductia.modules.radiant.domain.models import (
    MAX_ACTIVE_AREA_PER_CIRCUIT_M2,
    HydraulicCircuit,
    PlacedPanel,
    ProjectFacts,
    RadiantDesignResult,
    RevisionMarker,
    RoomRadiantResult,
)
from ductia.modules.radiant.domain.regulations import evaluate_rite_compliance
from ductia.modules.radiant.ports.panel_solver import PanelLayoutSolver

_BATHROOM_KEYWORDS = ("BAÑO", "BANO", "ASEO", "BATH", "WC", "TOILET", "CH_")
_DEFAULT_EXCLUDED_KEYWORDS = (
    "GARAJE",
    "GARAGE",
    "TERRAZA",
    "PORCHE",
    "PISCINA",
    "ESCALERA",
    "STAIR",
    "INSTALACION",
    "TRASTERO",
    "PATIO",
    "BALCON",
)


def is_bathroom_room(room_name: str) -> bool:
    """Heuristically identify wet/bathroom rooms (heating-only & 600x600 default)."""
    up = room_name.upper()
    return any(keyword in up for keyword in _BATHROOM_KEYWORDS)


def default_excluded_room_ids(floor_plan: FloorPlan) -> frozenset[str]:
    """Identify spaces normally excluded from radiant ceilings (garage, terrace, stairs)."""
    excluded: set[str] = set()
    for room in floor_plan.rooms:
        up = room.name.upper()
        if any(keyword in up for keyword in _DEFAULT_EXCLUDED_KEYWORDS):
            excluded.add(room.id)
    return frozenset(excluded)


# NOTE(learning-es): Caso de uso principal del módulo `radiant`. Recibe un `FloorPlan` limpio
# del módulo `cad` + los `ProjectFacts` confirmados por el técnico y ejecuta:
# 1) Implantación optimizada de paneles (vía puerto PanelLayoutSolver)
# 2) Agrupación en vías hidráulicas (≤ 12 m²/vía) y pérdida de carga por curva de ensayo
# 3) Balance potencia aportada (EN 14037 / EN 14240) vs carga estimada (CTE DB-HE)
# 4) Comprobaciones normativas RITE (punto de rocío Magnus, aislamiento, art. 15)
class DesignRadiantCeiling:
    """Use case producing a complete deterministic radiant ceiling design (0 LLM tokens)."""

    def __init__(self, solver: PanelLayoutSolver) -> None:
        self._solver = solver

    def execute(
        self,
        floor_plan: FloorPlan,
        facts: ProjectFacts,
    ) -> RadiantDesignResult:
        """Run deterministic radiant ceiling sizing, panel layout, circuits, and RITE checks."""
        room_results: list[RoomRadiantResult] = []
        all_circuits: list[HydraulicCircuit] = []
        all_markers: list[RevisionMarker] = []
        warnings: list[str] = list(floor_plan.warnings)

        next_circuit_number = 1
        used_2000_panel = False

        for room in floor_plan.rooms:
            bathroom = is_bathroom_room(room.name)
            included = room.id not in facts.excluded_room_ids

            est_heat_load = round(room.area_m2 * facts.climate_zone.predesign_heating_w_m2, 1)
            est_cool_load = (
                0.0
                if (bathroom and facts.bathrooms_heating_only)
                else round(room.area_m2 * facts.climate_zone.predesign_cooling_w_m2, 1)
            )

            if not included:
                room_results.append(
                    RoomRadiantResult(
                        room_id=room.id,
                        room_name=room.name,
                        room_area_m2=room.area_m2,
                        is_bathroom=bathroom,
                        included=False,
                        panels=(),
                        circuits=(),
                        active_area_m2=0.0,
                        active_ratio_pct=0.0,
                        heating_power_w=0.0,
                        cooling_power_w=0.0,
                        estimated_heating_load_w=0.0,
                        estimated_cooling_load_w=0.0,
                        panel_counts_by_type={},
                        notes=("Excluida del techo radiante en Project Facts.",),
                    )
                )
                continue

            neighbor_polys = tuple(
                other.polygon_m
                for other in floor_plan.rooms
                if other.id != room.id and len(other.polygon_m) >= 3
            )
            raw_panels, room_strips, room_markers = self._solver.solve_room_layout(
                room,
                is_bathroom=bathroom,
                facts=facts,
                window_segments_m=floor_plan.window_segments_m,
                luminaire_points_m=floor_plan.luminaire_points_m,
                neighbor_polygons_m=neighbor_polys,
            )
            all_markers.extend(room_markers)

            # Group panels into hydraulic circuits (≤ 12.0 m² active per circuit)
            assigned_panels, room_circuits, next_circuit_number = self._group_circuits(
                room=room,
                panels=raw_panels,
                is_bathroom=bathroom,
                start_circuit=next_circuit_number,
            )
            all_circuits.extend(room_circuits)

            counts = Counter(p.panel_type.value for p in assigned_panels)
            if PanelType.GYPSUM_2000.value in counts:
                used_2000_panel = True

            active_area = round(sum(p.area_m2 for p in assigned_panels), 2)
            active_ratio = round(100.0 * active_area / room.area_m2, 1) if room.area_m2 > 0 else 0.0

            heat_w = 0.0
            cool_w = 0.0
            for panel in assigned_panels:
                spec = PANEL_CATALOG[panel.panel_type]
                heat_w += panel.area_m2 * spec.heating_w_per_m2(
                    facts.winter_mean_water_c, facts.winter_ambient_c
                )
                if not (bathroom and facts.bathrooms_heating_only):
                    cool_w += panel.area_m2 * spec.cooling_w_per_m2(
                        facts.summer_mean_water_c, facts.summer_ambient_c
                    )

            heat_w = round(heat_w, 1)
            cool_w = round(cool_w, 1)

            notes: list[str] = []
            if active_ratio < facts.min_active_ratio * 100.0:
                min_pct = facts.min_active_ratio * 100
                msg = (
                    f"Cobertura activa baja ({active_ratio:.1f} % < {min_pct:.0f} %) "
                    f"en '{room.name}' — revisar geometría/obstáculos."
                )
                notes.append(msg)
                if room.centroid_m is not None:
                    all_markers.append(
                        RevisionMarker(
                            x=room.centroid_m.x,
                            y=room.centroid_m.y,
                            reason=msg,
                            room_id=room.id,
                        )
                    )

            if heat_w < est_heat_load:
                deficit = round(est_heat_load - heat_w, 0)
                notes.append(
                    f"Déficit estimado de calor: {deficit:.0f} W frente a carga de prediseño."
                )
            if not (bathroom and facts.bathrooms_heating_only) and cool_w < est_cool_load:
                deficit_c = round(est_cool_load - cool_w, 0)
                notes.append(
                    f"Déficit estimado de frío sensible: {deficit_c:.0f} W "
                    "(apoyar con deshumidificador integrado)."
                )
            if bathroom and facts.bathrooms_heating_only:
                notes.append("Baño/aseo configurado solo calefacción (criterio RKS).")

            if room_strips:
                gap_mm = round(room_strips[0].gap_m * 1000)
                notes.append(
                    f"Conexión I00: espalda-espalda + {len(room_strips)} franja(s) de {gap_mm} mm."
                )

            room_results.append(
                RoomRadiantResult(
                    room_id=room.id,
                    room_name=room.name,
                    room_area_m2=room.area_m2,
                    is_bathroom=bathroom,
                    included=True,
                    panels=tuple(assigned_panels),
                    circuits=tuple(room_circuits),
                    active_area_m2=active_area,
                    active_ratio_pct=active_ratio,
                    heating_power_w=heat_w,
                    cooling_power_w=cool_w,
                    estimated_heating_load_w=est_heat_load,
                    estimated_cooling_load_w=est_cool_load,
                    panel_counts_by_type=dict(counts),
                    connection_strips=tuple(room_strips),
                    notes=tuple(notes),
                )
            )

        if used_2000_panel:
            warnings.append(
                "Panel 2000×1200: pérdida de carga hidráulica estimada con curva de 1000×1200 "
                "(sin informe Δp propio aún en CONTEXT)."
            )

        total_heat_w = sum(r.heating_power_w for r in room_results if r.included)
        total_cool_w = sum(r.cooling_power_w for r in room_results if r.included)
        max_circuit_area = max((c.active_area_m2 for c in all_circuits), default=0.0)

        dew_point_c, normative_checks = evaluate_rite_compliance(
            summer_ambient_c=facts.summer_ambient_c,
            summer_rh_pct=facts.summer_rh_pct,
            summer_supply_water_c=facts.summer_supply_c,
            winter_ambient_c=facts.winter_ambient_c,
            total_heating_w=total_heat_w,
            total_cooling_w=total_cool_w,
            max_circuit_area_m2=max_circuit_area,
            total_circuits=len(all_circuits),
        )

        return RadiantDesignResult(
            facts=facts,
            rooms=tuple(room_results),
            circuits=tuple(all_circuits),
            revision_markers=tuple(all_markers),
            dew_point_c=dew_point_c,
            normative_checks=normative_checks,
            warnings=tuple(warnings),
        )

    @staticmethod
    def _group_circuits(
        *,
        room: Room,
        panels: list[PlacedPanel],
        is_bathroom: bool,
        start_circuit: int,
    ) -> tuple[list[PlacedPanel], list[HydraulicCircuit], int]:
        if not panels:
            return [], [], start_circuit

        # Sort spatially (left-to-right, bottom-to-top) so circuits stay physically grouped
        ordered = sorted(panels, key=lambda p: (round(p.x0, 2), round(p.y0, 2)))
        groups: list[list[PlacedPanel]] = []
        current: list[PlacedPanel] = []
        current_area = 0.0

        for panel in ordered:
            if current and current_area + panel.area_m2 > MAX_ACTIVE_AREA_PER_CIRCUIT_M2 + 1e-6:
                groups.append(current)
                current = [panel]
                current_area = panel.area_m2
            else:
                current.append(panel)
                current_area += panel.area_m2
        if current:
            groups.append(current)

        flow_l_min = 2.0 if is_bathroom else 3.5
        mass_flow_kg_h = flow_l_min * 60.0

        assigned_panels: list[PlacedPanel] = []
        circuits: list[HydraulicCircuit] = []
        circuit_no = start_circuit

        for grp in groups:
            area_m2 = round(sum(p.area_m2 for p in grp), 2)
            # Panels in a circuit are fed in parallel -> flow splits across panels
            per_panel_flow = mass_flow_kg_h / max(1, len(grp))
            max_dp = max(PANEL_CATALOG[p.panel_type].pressure_drop_pa(per_panel_flow) for p in grp)
            for p in grp:
                assigned_panels.append(
                    PlacedPanel(
                        panel_type=p.panel_type,
                        x0=p.x0,
                        y0=p.y0,
                        x1=p.x1,
                        y1=p.y1,
                        circuit_number=circuit_no,
                        outlet_side=p.outlet_side,
                    )
                )
            circuits.append(
                HydraulicCircuit(
                    circuit_number=circuit_no,
                    room_id=room.id,
                    room_name=room.name,
                    panel_count=len(grp),
                    active_area_m2=area_m2,
                    design_flow_l_min=flow_l_min,
                    pressure_drop_pa=round(max_dp, 1),
                )
            )
            circuit_no += 1

        return assigned_panels, circuits, circuit_no


def build_cad_overlay(
    design: RadiantDesignResult,
    floor_plan: FloorPlan,
) -> CadOverlay:
    """Translate a RadiantDesignResult into generic CAD overlay primitives for DXF/SVG output."""
    layers = (
        OverlayLayerSpec("DUCTIA_PANEL_2000", 30, "#38bdf8"),
        OverlayLayerSpec("DUCTIA_PANEL_1000", 40, "#22c55e"),
        OverlayLayerSpec("DUCTIA_PANEL_500", 50, "#f59e0b"),
        OverlayLayerSpec("DUCTIA_PANEL_600", 60, "#a855f7"),
        OverlayLayerSpec("DUCTIA_CONNECTIONS", 2, "#facc15"),
        OverlayLayerSpec("DUCTIA_CIRCUITS", 7, "#e2e8f0"),
        OverlayLayerSpec("DUCTIA_TEXTS", 7, "#f8fafc"),
        OverlayLayerSpec("DUCTIA_REVISION", 6, "#e879f9"),
    )

    room_centroids = {r.id: r.centroid_m for r in floor_plan.rooms}
    rects: list[OverlayRect] = []
    texts: list[OverlayText] = []
    circles: list[OverlayCircle] = []
    lines: list[OverlayLine] = []

    for room_res in design.rooms:
        if not room_res.included:
            continue
        for strip in room_res.connection_strips:
            lines.append(
                OverlayLine(
                    layer="DUCTIA_CONNECTIONS",
                    x0=strip.x0,
                    y0=strip.y0,
                    x1=strip.x1,
                    y1=strip.y1,
                    label=f"Franja conexión {round(strip.gap_m * 1000)} mm ({room_res.room_name})",
                    color="#facc15",
                    dashed=True,
                )
            )
        for panel in room_res.panels:
            spec = PANEL_CATALOG[panel.panel_type]
            rects.append(
                OverlayRect(
                    layer=spec.dxf_layer,
                    x0=panel.x0,
                    y0=panel.y0,
                    x1=panel.x1,
                    y1=panel.y1,
                    label=f"V{panel.circuit_number}",
                    fill_color=spec.hex_color,
                )
            )
            cx = (panel.x0 + panel.x1) / 2.0
            cy = (panel.y0 + panel.y1) / 2.0
            texts.append(
                OverlayText(
                    layer="DUCTIA_CIRCUITS",
                    x=cx,
                    y=cy,
                    text=f"V{panel.circuit_number}",
                    height_m=0.14,
                    color="#0f172a",
                )
            )

        centroid = room_centroids.get(room_res.room_id)
        if centroid is not None:
            texts.append(
                OverlayText(
                    layer="DUCTIA_TEXTS",
                    x=centroid.x,
                    y=centroid.y,
                    text=(
                        f"{room_res.room_name} | {room_res.active_area_m2:.1f}m2 "
                        f"({room_res.active_ratio_pct:.0f}%)"
                    ),
                    height_m=0.16,
                    color="#f8fafc",
                )
            )

    for marker in design.revision_markers:
        circles.append(
            OverlayCircle(
                layer="DUCTIA_REVISION",
                x=marker.x,
                y=marker.y,
                radius_m=0.12,
                label=marker.reason,
                color="#e879f9",
            )
        )

    return CadOverlay(
        layers=layers,
        rects=tuple(rects),
        texts=tuple(texts),
        circles=tuple(circles),
        lines=tuple(lines),
    )
