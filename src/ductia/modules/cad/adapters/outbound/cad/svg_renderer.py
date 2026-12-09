"""Deterministic vector SVG renderer for base architecture and radiant ceiling overlays."""

from html import escape

from ductia.modules.cad.domain.models import FloorPlan
from ductia.modules.cad.domain.overlay import CadOverlay


# NOTE(learning-es): Renderizador visual vectorial (SVG puro en Python, cero dependencias
# pesadas como matplotlib). Normaliza coordenadas (incluyendo UTM gigantes) a un viewBox
# nítido e invierte el eje Y (DXF crece hacia arriba; SVG hacia abajo), agrupando cada
# capa en `<g data-layer="...">` para poder encenderlas/apagarlas en la UI web sin recargar.
class SvgFloorPlanRenderer:
    """Deterministic SVG renderer implementing the FloorPlanRenderer protocol."""

    def render_svg(
        self,
        floor_plan: FloorPlan,
        overlay: CadOverlay | None = None,
    ) -> str:
        """Render the architectural base and optional engineering overlay as clean SVG."""
        bounds = self._compute_focus_bounds(floor_plan, overlay)
        if bounds is None:
            return (
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 400">'
                '<rect width="800" height="400" fill="#0f172a"/>'
                '<text x="400" y="200" fill="#94a3b8" text-anchor="middle" '
                'font-family="sans-serif" font-size="16">No drawable geometry found</text></svg>'
            )

        min_x, min_y, max_x, max_y = bounds
        span_x = max(max_x - min_x, 1.0)
        span_y = max(max_y - min_y, 1.0)
        pad = max(span_x, span_y) * 0.08
        min_x -= pad
        max_x += pad
        min_y -= pad
        max_y += pad
        span_x = max_x - min_x
        span_y = max_y - min_y

        target_w = 1200.0
        scale = target_w / span_x
        target_h = max(360.0, min(1400.0, span_y * scale))
        if span_y * scale > 1400.0:
            scale = 1400.0 / span_y
            target_w = span_x * scale

        def sx(x: float) -> float:
            return round((x - min_x) * scale, 2)

        def sy(y: float) -> float:
            return round((max_y - y) * scale, 2)

        parts: list[str] = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {target_w:.1f} {target_h:.1f}" '
            'id="ductia-svg" style="width:100%;height:100%;background:#0b1120;display:block;">',
            "<defs>"
            '<pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">'
            '<path d="M 40 0 L 0 0 0 40" fill="none" stroke="#1e293b" stroke-width="0.6"/>'
            "</pattern>"
            "</defs>",
            f'<rect width="{target_w:.1f}" height="{target_h:.1f}" fill="url(#grid)"/>',
        ]

        # Layer 1: Room polygons (soft fill so zones are clearly legible)
        parts.append('<g data-layer="rooms">')
        for room in floor_plan.rooms:
            if len(room.polygon_m) < 3:
                continue
            pts_attr = " ".join(f"{sx(pt.x)},{sy(pt.y)}" for pt in room.polygon_m)
            title = escape(f"{room.name} ({room.area_m2:.2f} m²)")
            parts.append(
                f'<polygon points="{pts_attr}" fill="#1e293b" fill-opacity="0.55" '
                f'stroke="#475569" stroke-width="1.2"><title>{title}</title></polygon>'
            )
        parts.append("</g>")

        # Layer 2: Base architecture wireframe (walls, doors, windows)
        parts.append('<g data-layer="arch">')
        window_layers = {seg.layer for seg in floor_plan.window_segments_m}
        for seg in floor_plan.base_segments_m:
            # Skip segments far outside the focused rooms viewport (e.g. distant parcel borders)
            if (
                max(seg.start.x, seg.end.x) < min_x
                or min(seg.start.x, seg.end.x) > max_x
                or max(seg.start.y, seg.end.y) < min_y
                or min(seg.start.y, seg.end.y) > max_y
            ):
                continue
            is_win = seg.layer in window_layers
            stroke = "#38bdf8" if is_win else "#94a3b8"
            width = "2.4" if is_win else "1.1"
            parts.append(
                f'<line x1="{sx(seg.start.x)}" y1="{sy(seg.start.y)}" '
                f'x2="{sx(seg.end.x)}" y2="{sy(seg.end.y)}" '
                f'stroke="{stroke}" stroke-width="{width}" stroke-opacity="0.85"/>'
            )
        parts.append("</g>")

        # Layer 3: Radiant panels overlay
        if overlay is not None:
            parts.append('<g data-layer="panels">')
            for rect in overlay.rects:
                x_left = min(sx(rect.x0), sx(rect.x1))
                y_top = min(sy(rect.y0), sy(rect.y1))
                w_px = abs(sx(rect.x1) - sx(rect.x0))
                h_px = abs(sy(rect.y1) - sy(rect.y0))
                area_m2 = abs((rect.x1 - rect.x0) * (rect.y1 - rect.y0))
                tip = escape(f"{rect.layer} · {rect.label} · {area_m2:.2f} m²")
                parts.append(
                    f'<rect x="{x_left:.2f}" y="{y_top:.2f}" '
                    f'width="{w_px:.2f}" height="{h_px:.2f}" '
                    f'fill="{rect.fill_color}" fill-opacity="0.52" '
                    f'stroke="{rect.fill_color}" stroke-width="1.3" rx="1.5">'
                    f"<title>{tip}</title></rect>"
                )
            parts.append("</g>")

            # Layer 3b: Hydraulic connection corridors (DUCTIA_CONNECTIONS)
            parts.append('<g data-layer="connections">')
            for line in overlay.lines:
                dash = ' stroke-dasharray="4 3"' if line.dashed else ""
                parts.append(
                    f'<line x1="{sx(line.x0)}" y1="{sy(line.y0)}" '
                    f'x2="{sx(line.x1)}" y2="{sy(line.y1)}" '
                    f'stroke="{line.color}" stroke-width="1.6" stroke-opacity="0.9"{dash}>'
                    f"<title>{escape(line.label)}</title></line>"
                )
            parts.append("</g>")

            # Layer 4: Circuit numbers inside panels (scaled cleanly to each panel)
            parts.append('<g data-layer="circuits">')
            for rect in overlay.rects:
                if not rect.label:
                    continue
                x_left = min(sx(rect.x0), sx(rect.x1))
                y_top = min(sy(rect.y0), sy(rect.y1))
                w_px = abs(sx(rect.x1) - sx(rect.x0))
                h_px = abs(sy(rect.y1) - sy(rect.y0))
                cx = x_left + w_px / 2.0
                cy = y_top + h_px / 2.0
                c_font = max(1.8, min(9.5, min(w_px, h_px) * 0.42))
                parts.append(
                    f'<text x="{cx:.2f}" y="{cy:.2f}" fill="#f8fafc" '
                    f'font-family="ui-monospace,SFMono-Regular,monospace" '
                    f'font-size="{c_font:.2f}" '
                    f'font-weight="700" text-anchor="middle" dominant-baseline="central" '
                    f'pointer-events="none">{escape(rect.label)}</text>'
                )
            parts.append("</g>")

            # Layer 5: Compact world-proportional room labels (never clamp to huge px)
            parts.append('<g data-layer="labels">')
            label_font = max(2.4, min(11.0, 0.22 * scale))
            sub_font = max(2.0, label_font * 0.82)
            halo_w = max(0.5, label_font * 0.24)
            for txt in overlay.texts:
                if txt.layer != "DUCTIA_TEXTS":
                    continue
                lx = sx(txt.x)
                ly = sy(txt.y)
                if " | " in txt.text:
                    line1, line2 = txt.text.split(" | ", 1)
                    parts.append(
                        f'<text x="{lx}" y="{ly}" fill="#f8fafc" '
                        f'font-family="system-ui,-apple-system,sans-serif" '
                        f'font-size="{label_font:.2f}" font-weight="600" '
                        f'text-anchor="middle" dominant-baseline="central" '
                        f'paint-order="stroke" stroke="#0b1120" stroke-width="{halo_w:.2f}" '
                        f'pointer-events="none">'
                        f'<tspan x="{lx}" dy="-0.55em">{escape(line1)}</tspan>'
                        f'<tspan x="{lx}" dy="1.25em" font-size="{sub_font:.2f}" '
                        f'fill="#bae6fd">{escape(line2)}</tspan></text>'
                    )
                else:
                    parts.append(
                        f'<text x="{lx}" y="{ly}" fill="#f8fafc" '
                        f'font-family="system-ui,-apple-system,sans-serif" '
                        f'font-size="{label_font:.2f}" font-weight="600" '
                        f'text-anchor="middle" dominant-baseline="central" '
                        f'paint-order="stroke" stroke="#0b1120" stroke-width="{halo_w:.2f}" '
                        f'pointer-events="none">{escape(txt.text)}</text>'
                    )
            parts.append("</g>")

            # Layer 6: Revision markers (DUCTIA_REVISION)
            parts.append('<g data-layer="revision">')
            for circle in overlay.circles:
                r_px = max(2.4, min(12.0, circle.radius_m * scale))
                parts.append(
                    f'<circle cx="{sx(circle.x)}" cy="{sy(circle.y)}" r="{r_px:.2f}" '
                    f'fill="none" stroke="{circle.color}" stroke-width="1.6" '
                    f'stroke-dasharray="2.5 1.5">'
                    f"<title>{escape(circle.label)}</title></circle>"
                )
            parts.append("</g>")
        else:
            # Base-only room labels before radiant calculation runs
            parts.append('<g data-layer="labels">')
            label_font = max(2.4, min(11.0, 0.22 * scale))
            halo_w = max(0.5, label_font * 0.24)
            for room in floor_plan.rooms:
                if room.centroid_m is None:
                    continue
                lx = sx(room.centroid_m.x)
                ly = sy(room.centroid_m.y)
                parts.append(
                    f'<text x="{lx}" y="{ly}" fill="#e2e8f0" '
                    f'font-family="system-ui,-apple-system,sans-serif" '
                    f'font-size="{label_font:.2f}" font-weight="600" '
                    f'text-anchor="middle" dominant-baseline="central" '
                    f'paint-order="stroke" stroke="#0b1120" stroke-width="{halo_w:.2f}">'
                    f'<tspan x="{lx}" dy="-0.55em">{escape(room.name)}</tspan>'
                    f'<tspan x="{lx}" dy="1.25em" font-size="{label_font * 0.82:.2f}" '
                    f'fill="#94a3b8">{room.area_m2:.1f} m²</tspan></text>'
                )
            parts.append("</g>")

        parts.append("</svg>")
        return "".join(parts)

    @staticmethod
    def _compute_focus_bounds(
        floor_plan: FloorPlan,
        overlay: CadOverlay | None,
    ) -> tuple[float, float, float, float] | None:
        xs: list[float] = []
        ys: list[float] = []

        # Prefer tight focus around extracted rooms (avoids distant parcel lines in UTM plans)
        for room in floor_plan.rooms:
            for pt in room.polygon_m:
                xs.append(pt.x)
                ys.append(pt.y)

        if overlay is not None:
            for rect in overlay.rects:
                xs.extend([rect.x0, rect.x1])
                ys.extend([rect.y0, rect.y1])

        if not xs and floor_plan.base_segments_m:
            for seg in floor_plan.base_segments_m:
                xs.extend([seg.start.x, seg.end.x])
                ys.extend([seg.start.y, seg.end.y])

        if not xs and floor_plan.bounding_box is not None:
            bb = floor_plan.bounding_box
            return (bb.min_x, bb.min_y, bb.max_x, bb.max_y)

        if not xs:
            return None

        return (min(xs), min(ys), max(xs), max(ys))
