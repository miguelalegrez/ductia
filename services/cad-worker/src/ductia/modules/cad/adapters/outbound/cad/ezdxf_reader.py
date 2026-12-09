"""Outbound CAD adapter powered by ezdxf and shapely (0 LLM tokens)."""

import io
import re
from collections import Counter, defaultdict
from pathlib import Path

import ezdxf
from ezdxf import recover
from ezdxf.document import Drawing
from ezdxf.lldxf.const import DXFError, DXFStructureError
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polygonize, unary_union

from ductia.modules.cad.domain.models import (
    BoundingBox,
    CadUnits,
    DxfSecurityLimits,
    FloorPlan,
    LayerMapping,
    LayerRole,
    LayerSummary,
    Point2D,
    Room,
    Segment2D,
)
from ductia.shared.errors import CadReadError, CadValidationError

_MTEXT_CONTROL_RE = re.compile(r"\\[A-Za-z][^;]*;|[{}]")
_NUMERIC_ONLY_RE = re.compile(r"^\s*[\d.,+\-]+\s*(?:m2|m²|mm|cm|m)?\s*$", re.IGNORECASE)
_SURFACE_PREFIX_RE = re.compile(r"^\s*S\s*=", re.IGNORECASE)
_MAX_BASE_SEGMENTS = 6_000


# NOTE(learning-es): Este es el Adaptador Outbound de CAD (Hexagonal Architecture).
# Aquí SÍ vivimos con `ezdxf` y `shapely`, porque su trabajo es traducir el mundo sucio
# de los archivos .dxf reales a objetos puros de `domain/` (`FloorPlan`, `Room`, `BoundingBox`).
# Si mañana cambiáramos de librería CAD, solo tocaríamos este archivo sin tocar el dominio.
class EzdxfFloorPlanReader:
    """Deterministic DXF reader implementing the FloorPlanReader protocol."""

    def read_from_path(
        self,
        path: Path,
        limits: DxfSecurityLimits,
        units_override: CadUnits | None = None,
        layer_mapping: LayerMapping | None = None,
    ) -> FloorPlan:
        """Validate, safely load, and extract architectural geometry from a .dxf file."""
        self._validate_path(path, limits)

        warnings: list[str] = []
        doc = self._load_document_with_recovery(path, warnings)
        msp = doc.modelspace()

        total_entities = len(msp)
        limits.validate_entity_count(total_entities)

        dxf_version = str(doc.dxfversion or "UNKNOWN")
        insunits_raw = doc.header.get("$INSUNITS", None)
        declared_units = CadUnits.from_insunits(
            int(insunits_raw) if isinstance(insunits_raw, int) else None
        )

        # Pass 1: Inventory layers, entity types, XREFs, and raw texts
        layer_counts: Counter[str] = Counter()
        layer_types: defaultdict[str, set[str]] = defaultdict(set)
        xref_layers_set: set[str] = set()
        raw_texts: list[tuple[str, str, tuple[float, float]]] = []
        raw_xs: list[float] = []
        raw_ys: list[float] = []

        for entity in msp:
            etype = entity.dxftype()
            layer = str(entity.dxf.get("layer", "0"))
            layer_counts[layer] += 1
            layer_types[layer].add(etype)
            if "|" in layer:
                xref_layers_set.add(layer)

            if etype == "TEXT":
                txt = self._clean_cad_text(str(entity.dxf.get("text", "")))
                ins = entity.dxf.get("insert", None)
                if txt and ins is not None:
                    raw_texts.append((layer, txt, (float(ins.x), float(ins.y))))
                    raw_xs.append(float(ins.x))
                    raw_ys.append(float(ins.y))
            elif etype == "MTEXT":
                txt = self._clean_cad_text(
                    entity.plain_text() if hasattr(entity, "plain_text") else str(entity.text)
                )
                ins = entity.dxf.get("insert", None)
                if txt and ins is not None:
                    raw_texts.append((layer, txt, (float(ins.x), float(ins.y))))
                    raw_xs.append(float(ins.x))
                    raw_ys.append(float(ins.y))
            elif etype == "LINE":
                s = entity.dxf.start
                e = entity.dxf.end
                raw_xs.extend([float(s.x), float(e.x)])
                raw_ys.extend([float(s.y), float(e.y)])
            elif etype == "LWPOLYLINE":
                for x, y in entity.get_points("xy"):
                    raw_xs.append(float(x))
                    raw_ys.append(float(y))

        # Include declared XREF layers from layer table even if empty in modelspace
        for layer_entry in doc.layers:
            lname = str(layer_entry.dxf.name)
            if "|" in lname:
                xref_layers_set.add(lname)

        xref_layers = tuple(sorted(xref_layers_set))
        if xref_layers:
            warnings.append(
                f"Detected {len(xref_layers)} XREF layer(s) ('|'). External DWG references are "
                "not embedded inside DXF; bind XREFs or upload the architectural DXF directly."
            )

        # Build LayerSummary objects with deterministic role suggestions
        layers_list: list[LayerSummary] = []
        for lname in sorted(layer_counts.keys()):
            etypes = frozenset(layer_types[lname])
            is_xref = "|" in lname
            role = LayerRole.XREF if is_xref else self._suggest_layer_role(lname, etypes)
            layers_list.append(
                LayerSummary(
                    name=lname,
                    entity_count=layer_counts[lname],
                    entity_types=etypes,
                    suggested_role=role,
                    is_xref=is_xref,
                )
            )
        layers = tuple(layers_list)

        # Bounding box in raw drawing coordinates
        bbox_raw: BoundingBox | None = None
        if raw_xs and raw_ys:
            bbox_raw = BoundingBox(
                min_x=min(raw_xs),
                min_y=min(raw_ys),
                max_x=max(raw_xs),
                max_y=max(raw_ys),
            )

        is_utm = bool(
            bbox_raw is not None
            and (abs(bbox_raw.min_x) > 10_000 or abs(bbox_raw.min_y) > 10_000)
            and max(bbox_raw.width, bbox_raw.height) < 5_000
        )
        if is_utm:
            warnings.append(
                "Drawing uses large UTM georeferenced coordinates; output DXF will preserve exact "
                "original coordinates for 0,0 AutoCAD paste/XREF."
            )

        effective_units = self._resolve_effective_units(
            declared_units=declared_units,
            units_override=units_override,
            bbox_raw=bbox_raw,
            warnings=warnings,
        )
        scale_to_m = effective_units.to_meters_factor or 1.0

        # Resolve semantic layer sets (user override takes priority over heuristics)
        role_by_layer = {layer.name: layer.suggested_role for layer in layers}
        wall_layers = (
            layer_mapping.wall_layers
            if layer_mapping and layer_mapping.wall_layers
            else frozenset(name for name, role in role_by_layer.items() if role is LayerRole.WALL)
        )
        room_layers = (
            layer_mapping.room_layers
            if layer_mapping and layer_mapping.room_layers
            else frozenset(
                name for name, role in role_by_layer.items() if role is LayerRole.ROOM_POLYLINE
            )
        )
        window_layers = (
            layer_mapping.window_layers
            if layer_mapping and layer_mapping.window_layers
            else frozenset(name for name, role in role_by_layer.items() if role is LayerRole.WINDOW)
        )
        luminaire_layers = (
            layer_mapping.luminaire_layers
            if layer_mapping and layer_mapping.luminaire_layers
            else frozenset(
                name for name, role in role_by_layer.items() if role is LayerRole.LUMINAIRE
            )
        )
        text_layers = (
            layer_mapping.text_layers
            if layer_mapping and layer_mapping.text_layers
            else frozenset(name for name, role in role_by_layer.items() if role is LayerRole.TEXT)
        )

        # Pass 2: Extract geometry in meters (walls, explicit room polylines, windows, luminaires)
        base_segments_m: list[Segment2D] = []
        window_segments_m: list[Segment2D] = []
        luminaire_points_m: list[Point2D] = []
        wall_lines_m: list[LineString] = []
        explicit_room_polys: list[tuple[str, Polygon]] = []

        for entity in msp:
            etype = entity.dxftype()
            layer = str(entity.dxf.get("layer", "0"))
            role = role_by_layer.get(layer, LayerRole.OTHER)

            if etype == "LINE":
                p1 = Point2D(
                    float(entity.dxf.start.x) * scale_to_m, float(entity.dxf.start.y) * scale_to_m
                )
                p2 = Point2D(
                    float(entity.dxf.end.x) * scale_to_m, float(entity.dxf.end.y) * scale_to_m
                )
                seg = Segment2D(p1, p2, layer)
                if layer in wall_layers:
                    wall_lines_m.append(LineString([(p1.x, p1.y), (p2.x, p2.y)]))
                if layer in window_layers:
                    window_segments_m.append(seg)
                if len(base_segments_m) < _MAX_BASE_SEGMENTS and (
                    layer in wall_layers
                    or layer in window_layers
                    or role in {LayerRole.DOOR, LayerRole.ROOM_POLYLINE}
                ):
                    base_segments_m.append(seg)

            elif etype == "LWPOLYLINE":
                pts_m = [
                    (float(x) * scale_to_m, float(y) * scale_to_m)
                    for x, y in entity.get_points("xy")
                ]
                if len(pts_m) < 2:
                    continue
                is_closed = bool(entity.closed) or (
                    len(pts_m) >= 3
                    and abs(pts_m[0][0] - pts_m[-1][0]) < 1e-3
                    and abs(pts_m[0][1] - pts_m[-1][1]) < 1e-3
                )
                if layer in room_layers and is_closed and len(pts_m) >= 3:
                    poly = self._safe_polygon(pts_m)
                    if poly is not None and poly.area >= 1.0:
                        explicit_room_polys.append((layer, poly))
                elif layer in wall_layers:
                    ring = [*pts_m, pts_m[0]] if is_closed else pts_m
                    for i in range(len(ring) - 1):
                        wall_lines_m.append(LineString([ring[i], ring[i + 1]]))
                if len(base_segments_m) < _MAX_BASE_SEGMENTS and (
                    layer in wall_layers or layer in room_layers or layer in window_layers
                ):
                    ring = [*pts_m, pts_m[0]] if is_closed else pts_m
                    for i in range(len(ring) - 1):
                        if len(base_segments_m) >= _MAX_BASE_SEGMENTS:
                            break
                        base_segments_m.append(
                            Segment2D(
                                Point2D(ring[i][0], ring[i][1]),
                                Point2D(ring[i + 1][0], ring[i + 1][1]),
                                layer,
                            )
                        )

            elif etype == "INSERT":
                bname = str(entity.dxf.get("name", "")).upper()
                ins = entity.dxf.get("insert", None)
                if ins is not None and (
                    layer in luminaire_layers
                    or any(tok in bname for tok in ("PLUZ", "LUMIN", "DOWNLIGHT", "FOCO", "SPOT"))
                ):
                    luminaire_points_m.append(
                        Point2D(float(ins.x) * scale_to_m, float(ins.y) * scale_to_m)
                    )
            elif etype == "CIRCLE" and layer in luminaire_layers:
                c = entity.dxf.center
                luminaire_points_m.append(Point2D(float(c.x) * scale_to_m, float(c.y) * scale_to_m))

        # Filter text candidates in meters for room labeling
        texts_m: list[tuple[str, str, Point2D]] = []
        for layer, txt, (tx, ty) in raw_texts:
            if (
                not text_layers
                or layer in text_layers
                or role_by_layer.get(layer) is LayerRole.OTHER
            ):
                texts_m.append((layer, txt, Point2D(tx * scale_to_m, ty * scale_to_m)))

        # Extract rooms: prefer explicit room polylines; fallback to wall-line polygonization
        rooms = self._extract_rooms(
            explicit_room_polys=explicit_room_polys,
            wall_lines_m=wall_lines_m,
            wall_layer_label=", ".join(sorted(wall_layers)) if wall_layers else "A-WALL",
            texts_m=texts_m,
            warnings=warnings,
        )

        # Fallback: if base_segments_m is still empty, add room outlines so SVG is never blank
        if not base_segments_m and rooms:
            for room in rooms:
                pts = room.polygon_m
                for i in range(len(pts)):
                    base_segments_m.append(Segment2D(pts[i], pts[(i + 1) % len(pts)], room.layer))

        bbox_m: BoundingBox | None = None
        if bbox_raw is not None:
            bbox_m = BoundingBox(
                min_x=bbox_raw.min_x * scale_to_m,
                min_y=bbox_raw.min_y * scale_to_m,
                max_x=bbox_raw.max_x * scale_to_m,
                max_y=bbox_raw.max_y * scale_to_m,
            )

        unique_texts = tuple(dict.fromkeys(txt for _, txt, _ in raw_texts))

        return FloorPlan(
            source_name=path.name,
            dxf_version=dxf_version,
            declared_units=declared_units,
            effective_units=effective_units,
            total_entities=total_entities,
            layers=layers,
            rooms=rooms,
            texts=unique_texts,
            bounding_box=bbox_m,
            warnings=tuple(warnings),
            xref_layers=xref_layers,
            is_utm_georeferenced=is_utm,
            base_segments_m=tuple(base_segments_m),
            window_segments_m=tuple(window_segments_m),
            luminaire_points_m=tuple(luminaire_points_m),
        )

    def _validate_path(self, path: Path, limits: DxfSecurityLimits) -> None:
        if not path.exists() or not path.is_file():
            raise CadValidationError(f"DXF file does not exist: {path.name}")
        if path.suffix.lower() != ".dxf":
            raise CadValidationError(
                f"Unsupported file extension '{path.suffix}'; expected '.dxf'."
            )
        limits.validate_file_size(path.stat().st_size)

    def _load_document_with_recovery(self, path: Path, warnings: list[str]) -> Drawing:
        try:
            return ezdxf.readfile(path)
        except DXFStructureError as exc:
            # Attempt deterministic in-memory recovery for non-standard R12/LWPOLYLINE files
            try:
                raw_text = path.read_text(encoding="utf-8", errors="replace")
                repaired = self._repair_malformed_lwpolyline_dxf(raw_text)
                doc, auditor = recover.read(io.BytesIO(repaired.encode("utf-8")))
                warnings.append(
                    f"Recovered non-standard DXF structure in memory ({exc}); "
                    f"auditor fixes={len(auditor.fixes)}, errors={len(auditor.errors)}."
                )
                return doc
            except (DXFError, OSError, ValueError) as rec_exc:
                raise CadReadError(f"Failed to parse DXF '{path.name}': {rec_exc}") from rec_exc
        except (DXFError, OSError) as exc:
            raise CadReadError(f"Failed to read DXF '{path.name}': {exc}") from exc

    @staticmethod
    def _repair_malformed_lwpolyline_dxf(raw_text: str) -> str:
        """Normalize malformed R12 DXFs that contain LWPOLYLINE without AcDbPolyline subclass."""
        lines = raw_text.splitlines()
        tags: list[tuple[str, str]] = [
            (lines[i].strip(), lines[i + 1].strip()) for i in range(0, len(lines) - 1, 2)
        ]
        has_lwpolyline = any(c == "0" and v == "LWPOLYLINE" for c, v in tags)
        repaired: list[tuple[str, str]] = []
        idx = 0
        while idx < len(tags):
            code, value = tags[idx]
            if (
                has_lwpolyline
                and code == "9"
                and value == "$ACADVER"
                and idx + 1 < len(tags)
                and tags[idx + 1] == ("1", "AC1009")
            ):
                repaired.append((code, value))
                repaired.append(("1", "AC1015"))
                idx += 2
                continue
            if code == "0" and value == "LWPOLYLINE":
                entity_tags = [(code, value)]
                idx += 1
                while idx < len(tags) and tags[idx][0] != "0":
                    entity_tags.append(tags[idx])
                    idx += 1
                has_subclass = any(c == "100" and v == "AcDbPolyline" for c, v in entity_tags)
                if not has_subclass:
                    repaired.append(entity_tags[0])
                    repaired.append(("100", "AcDbEntity"))
                    rest: list[tuple[str, str]] = []
                    for c, v in entity_tags[1:]:
                        if c == "8":
                            repaired.append((c, v))
                        else:
                            rest.append((c, v))
                    repaired.append(("100", "AcDbPolyline"))
                    repaired.extend(rest)
                else:
                    repaired.extend(entity_tags)
            else:
                repaired.append((code, value))
                idx += 1
        return "\n".join(f"{c}\n{v}" for c, v in repaired) + "\n"

    @staticmethod
    def _suggest_layer_role(layer_name: str, entity_types: frozenset[str]) -> LayerRole:
        up = layer_name.upper()
        if "|" in up:
            return LayerRole.XREF
        if any(
            k in up for k in ("SUP_UTIL", "ROOM", "ESTANCIA", "RECINTO", "SPACE", "ZONE", "ZONA")
        ):
            return LayerRole.ROOM_POLYLINE
        if any(k in up for k in ("WALL", "MURO", "TABIQUE", "PARED", "3_03C", "CARGA")):
            return LayerRole.WALL
        if any(k in up for k in ("GLAZ", "WIND", "VENTANA", "FUSTERI", "CARPINT", "HUECO")):
            return LayerRole.WINDOW
        if any(k in up for k in ("DOOR", "PUERTA", "PORTA")):
            return LayerRole.DOOR
        if any(k in up for k in ("LUMIN", "ILUM", "PLUZ", "ELECTRIC", "ALUMBR", "LIGHT")):
            return LayerRole.LUMINAIRE
        if any(k in up for k in ("FURN", "MOBL", "MUEBL", "SANITARI", "EQUIP")):
            return LayerRole.FURNITURE
        if any(k in up for k in ("DIM", "COTA")):
            return LayerRole.DIMENSION
        if any(k in up for k in ("ANNO", "TEXT", "TXT", "ROTUL", "ETIQUET")):
            return LayerRole.TEXT
        if entity_types and entity_types.issubset({"TEXT", "MTEXT"}):
            return LayerRole.TEXT
        return LayerRole.OTHER

    @staticmethod
    def _resolve_effective_units(
        declared_units: CadUnits,
        units_override: CadUnits | None,
        bbox_raw: BoundingBox | None,
        warnings: list[str],
    ) -> CadUnits:
        if units_override is not None:
            if units_override != declared_units:
                warnings.append(
                    f"User overrode drawing units from declared '{declared_units}' "
                    f"to '{units_override}'."
                )
            return units_override

        if bbox_raw is None:
            return declared_units

        span = max(bbox_raw.width, bbox_raw.height)
        if declared_units is CadUnits.MILLIMETERS and 2.0 <= span <= 1_500.0:
            warnings.append(
                f"Unit mismatch detected: header $INSUNITS declares 'mm' but drawing span is "
                f"{bbox_raw.width:.2f} × {bbox_raw.height:.2f} (looks like meters). "
                "Using meters pending confirmation in Project Facts."
            )
            return CadUnits.METERS

        if declared_units in {CadUnits.UNITLESS, CadUnits.OTHER}:
            inferred = (
                CadUnits.METERS
                if span <= 1_500.0
                else (CadUnits.CENTIMETERS if span <= 50_000.0 else CadUnits.MILLIMETERS)
            )
            warnings.append(
                f"Header $INSUNITS is '{declared_units}'; inferred '{inferred}' from drawing span "
                f"({span:.1f}). Confirm units in Project Facts."
            )
            return inferred

        return declared_units

    def _extract_rooms(
        self,
        explicit_room_polys: list[tuple[str, Polygon]],
        wall_lines_m: list[LineString],
        wall_layer_label: str,
        texts_m: list[tuple[str, str, Point2D]],
        warnings: list[str],
    ) -> tuple[Room, ...]:
        candidates: list[tuple[str, Polygon]] = []

        if explicit_room_polys:
            candidates = explicit_room_polys
        elif wall_lines_m:
            noded = unary_union(wall_lines_m)
            for poly in polygonize(noded):
                if not poly.is_valid or poly.area < 1.5:
                    continue
                minx, miny, maxx, maxy = poly.bounds
                min_dim = min(maxx - minx, maxy - miny)
                # Filter out thin wall cavities (~0.10–0.35 m thick double-line walls)
                if min_dim < 0.60:
                    continue
                candidates.append((wall_layer_label, poly))

        rooms: list[Room] = []
        # Deterministic ordering (top-to-bottom, left-to-right)
        candidates.sort(
            key=lambda item: (-round(item[1].centroid.y, 1), round(item[1].centroid.x, 1))
        )

        for idx, (layer, poly) in enumerate(candidates, start=1):
            matched_labels = self._match_labels_for_polygon(poly, texts_m)
            if len(matched_labels) > 1:
                warnings.append(
                    f"Room polygon #{idx} ({poly.area:.2f} m²) contains multiple labels "
                    f"{list(matched_labels)} — check for missing interior partition wall."
                )
            room_name = " / ".join(matched_labels) if matched_labels else f"Room {idx}"
            coords = list(poly.exterior.coords)
            if len(coords) > 1 and coords[0] == coords[-1]:
                coords = coords[:-1]
            if len(coords) < 3:
                continue

            centroid = poly.centroid
            rooms.append(
                Room(
                    id=f"room-{idx}",
                    name=room_name,
                    layer=layer,
                    area_m2=round(float(poly.area), 2),
                    perimeter_m=round(float(poly.length), 2),
                    vertices_count=len(coords),
                    labels=tuple(matched_labels),
                    polygon_m=tuple(
                        Point2D(round(float(x), 4), round(float(y), 4)) for x, y in coords
                    ),
                    centroid_m=Point2D(round(float(centroid.x), 4), round(float(centroid.y), 4)),
                )
            )

        if not rooms:
            warnings.append(
                "No closed rooms were detected automatically. "
                "Check layer mapping (wall or room polyline layers)."
            )

        return tuple(rooms)

    @staticmethod
    def _match_labels_for_polygon(
        poly: Polygon,
        texts_m: list[tuple[str, str, Point2D]],
    ) -> list[str]:
        labels: list[str] = []
        for _, raw_txt, pt in texts_m:
            if not poly.contains(Point(pt.x, pt.y)):
                continue
            # Take primary name line (strip multiline S=... area annotations common in Spanish CAD)
            first_line = raw_txt.split("\n")[0].strip()
            if not first_line:
                continue
            if _NUMERIC_ONLY_RE.match(first_line) or _SURFACE_PREFIX_RE.match(first_line):
                continue
            # Ignore window dimension tags ("120x140") and wardrobe tags ("EP_...", "EG_...")
            if re.fullmatch(r"\d+(?:\.\d+)?\s*[xX×]\s*\d+(?:\.\d+)?", first_line):
                continue
            if re.match(r"^(?:EP|EG)_", first_line, re.IGNORECASE):
                continue
            if first_line not in labels:
                labels.append(first_line)
        return labels

    @staticmethod
    def _clean_cad_text(raw: str) -> str:
        text = raw.replace("\\P", "\n").replace("\\p", "\n")
        text = _MTEXT_CONTROL_RE.sub("", text)
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return "\n".join(lines)

    @staticmethod
    def _safe_polygon(points: list[tuple[float, float]]) -> Polygon | None:
        try:
            poly = Polygon(points)
            if not poly.is_valid:
                poly = poly.buffer(0)
            if poly.is_empty or not isinstance(poly, Polygon):
                return None
            return poly
        except Exception:
            return None
