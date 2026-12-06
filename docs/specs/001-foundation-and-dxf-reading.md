# Spec 001: Foundation, Health API, and Deterministic DXF Inspection

- **Status:** Draft (Session 1)
- **Issues:** #1, #2
- **Module:** `shared`, `modules/cad`
- **Related ADR:** [ADR-0001](../adr/0001-architecture-security-and-finops.md)

## 1. Goal

Establish the runnable Ductia backend foundation (Python 3.12, FastAPI, modular-hexagonal layout, `pytest`, `ruff`) and deliver the first deterministic vertical slice of `modules/cad`: safely reading a `.dxf` floor plan into pure domain objects without invoking any LLM (0 tokens).

## 2. Scope

### In Scope
1. **Shared Configuration & Security Limits (`src/ductia/shared/`)**
   - `Settings` loaded via `pydantic-settings` (`app_name`, `env`, `max_dxf_size_bytes`, `max_dxf_entities`).
   - Base domain error hierarchy (`DuctiaError`, `CadValidationError`, `CadReadError`).
2. **HTTP Health Endpoint (`src/ductia/main.py` & `modules/cad/adapters/inbound/api/`)**
   - `GET /health` returning `200 OK` with `{"status": "ok", "service": "ductia", "version": "0.1.0"}`.
3. **Pure CAD Domain (`src/ductia/modules/cad/domain/`)** — Python stdlib only
   - `CadUnits(StrEnum)`: supported DXF `$INSUNITS` (`MILLIMETERS`, `CENTIMETERS`, `METERS`, `UNITLESS`, `OTHER`) plus conversion factor to meters (`to_meters_factor`).
   - `BoundingBox` (frozen `@dataclass`): `min_x`, `min_y`, `max_x`, `max_y` with invariants (`max_x >= min_x`, `max_y >= min_y`) and computed `width`, `height`.
   - `LayerSummary` (frozen `@dataclass`): `name`, `entity_count`, `entity_types` (`frozenset[str]`).
   - `Room` (frozen `@dataclass`): `id`, `name`, `layer`, `area_m2`, `perimeter_m`, `vertices_count` with invariants (`area_m2 > 0`, `perimeter_m > 0`, `vertices_count >= 3`).
   - `FloorPlan` (frozen `@dataclass`): `source_name`, `dxf_version`, `units`, `total_entities`, `layers`, `rooms`, `texts`, `bounding_box`, with computed properties (`total_area_m2`, `room_count`, `is_scale_confirmed`).
   - `DxfSecurityLimits` (frozen `@dataclass`): `max_file_size_bytes` (default 25 MiB), `max_entity_count` (default 200,000), with validation helpers.
4. **Outbound Port (`src/ductia/modules/cad/ports/`)**
   - `FloorPlanReader(Protocol)`: `read_from_path(path: Path, limits: DxfSecurityLimits) -> FloorPlan`.
5. **Outbound Adapter (`src/ductia/modules/cad/adapters/outbound/cad/`)**
   - `EzdxfFloorPlanReader` using `ezdxf` + `shapely`:
     - Validates file existence, extension (`.dxf`), file size limit, and readable DXF structure.
     - Enforces `max_entity_count` before geometric processing.
     - Extracts DXF version, `$INSUNITS`, layer summaries, text annotations (`TEXT`/`MTEXT`), bounding box, and closed rooms/spaces (`LWPOLYLINE` closed polylines or polygons) with `shapely` area and perimeter converted to meters / square meters.
     - Matches nearby/contained text labels to detected rooms when available.
6. **Application Use Case (`src/ductia/modules/cad/application/`)**
   - `InspectFloorPlan`: orchestrates reading a DXF through `FloorPlanReader` with `DxfSecurityLimits` and returns `FloorPlan`.

### Out of Scope (Deferred to Later Specs)
- Visual PNG/SVG rendering (Issue #3).
- Radiant HVAC circuit routing and Spanish regulatory calculations (Issue #4).
- PostgreSQL persistence, S3 uploads, and LLM agent (Issues #4–#5).
- HTTP multipart upload endpoint for DXF files (will build on `InspectFloorPlan` once base reader is validated against real samples).

## 3. Edge Cases & Error Handling

- **Missing file or non-`.dxf` extension:** raise `CadValidationError`.
- **Oversized file (`size > max_file_size_bytes`):** reject before parsing with `CadValidationError`.
- **Corrupted/non-DXF file:** catch `ezdxf.DXFError` / `OSError` and raise `CadReadError`.
- **Entity explosion (`total_entities > max_entity_count`):** abort and raise `CadValidationError`.
- **Unitless DXF (`$INSUNITS == 0`):** do not silently fail; map to `CadUnits.UNITLESS`, flag `is_scale_confirmed == False` (surfaces to future *Project Facts* step), and avoid fabricating bogus square-meter assumptions without explicit unit info (or apply documented fallback clearly marked as unconfirmed).
- **Self-intersecting or degenerate closed polylines:** handle safely with `shapely` (`is_valid`, zero-area skipped) without crashing the whole floor plan.

## 4. Acceptance Criteria

- [ ] `GET /health` returns HTTP 200 and expected JSON payload (verified via FastAPI `TestClient`).
- [ ] `modules/cad/domain/` contains zero imports from `fastapi`, `pydantic`, `ezdxf`, or `shapely`.
- [ ] Unit tests cover all domain invariants (`CadUnits`, `BoundingBox`, `Room`, `FloorPlan`, `DxfSecurityLimits`).
- [ ] Integration tests generate a synthetic `.dxf` via `ezdxf` in a `pytest` fixture and verify exact room count, `area_m2`, `perimeter_m`, layer summaries, and security limit rejections.
- [ ] `InspectFloorPlan` successfully inspects the developer's local `samples/floor-plan-apartment.dxf` and outputs a clean, accurate summary.
- [ ] `uv run pytest` and `uv run ruff check .` pass with zero errors or warnings.
