"""Outbound DXF writer generating clean DUCTIA_* layered drawings without touching originals."""

import io

import ezdxf

from ductia.modules.cad.domain.models import CadUnits
from ductia.modules.cad.domain.overlay import CadOverlay

_INSUNITS_MAP: dict[CadUnits, int] = {
    CadUnits.MILLIMETERS: 4,
    CadUnits.CENTIMETERS: 5,
    CadUnits.METERS: 6,
    CadUnits.UNITLESS: 0,
    CadUnits.OTHER: 0,
}


# NOTE(learning-es): Este adaptador implementa `FloorPlanWriter` generando siempre un archivo
# .dxf NUEVO en memoria (nunca sobrescribe el plano original del arquitecto). Convierte
# automáticamente desde metros (dominio) de vuelta a las unidades originales del plano para
# que el usuario pueda pegarlo en AutoCAD en (0,0) con `_COPYBASE` / `_PASTECLIP`.
class EzdxfFloorPlanWriter:
    """Deterministic DXF exporter implementing the FloorPlanWriter protocol."""

    def export_overlay_bytes(
        self,
        overlay: CadOverlay,
        target_units: CadUnits,
    ) -> bytes:
        """Build a valid R2010 DXF document containing only clean DUCTIA_* overlay layers."""
        doc = ezdxf.new("R2010")
        doc.header["$INSUNITS"] = _INSUNITS_MAP.get(target_units, 6)
        msp = doc.modelspace()

        meters_per_unit = target_units.to_meters_factor or 1.0
        inv_scale = 1.0 / meters_per_unit

        for layer_spec in overlay.layers:
            if layer_spec.name not in doc.layers:
                doc.layers.add(layer_spec.name, color=layer_spec.aci_color)

        for rect in overlay.rects:
            x0, y0 = rect.x0 * inv_scale, rect.y0 * inv_scale
            x1, y1 = rect.x1 * inv_scale, rect.y1 * inv_scale
            msp.add_lwpolyline(
                [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
                close=True,
                dxfattribs={"layer": rect.layer},
            )

        for text in overlay.texts:
            msp.add_text(
                text.text,
                height=text.height_m * inv_scale,
                dxfattribs={
                    "layer": text.layer,
                    "insert": (text.x * inv_scale, text.y * inv_scale),
                },
            )

        for circle in overlay.circles:
            msp.add_circle(
                center=(circle.x * inv_scale, circle.y * inv_scale),
                radius=circle.radius_m * inv_scale,
                dxfattribs={"layer": circle.layer},
            )

        for line in overlay.lines:
            msp.add_line(
                start=(line.x0 * inv_scale, line.y0 * inv_scale),
                end=(line.x1 * inv_scale, line.y1 * inv_scale),
                dxfattribs={"layer": line.layer},
            )

        stream = io.StringIO()
        doc.write(stream)
        return stream.getvalue().encode("utf-8")
