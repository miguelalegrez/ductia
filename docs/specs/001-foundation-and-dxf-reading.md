# Spec 001: Foundation, Health API, and Deterministic DXF Inspection

- **Status:** Active (Session 1 — refined after inspecting real sample DXF)
- **Issues:** #1, #2
- **Module:** `shared`, `modules/cad`
- **Related ADR:** [ADR-0001](../adr/0001-architecture-security-and-finops.md)

## 1. Goal

Establish the runnable Ductia backend foundation (Python 3.12, FastAPI, modular-hexagonal layout, `pytest`, `ruff`) and deliver the first deterministic vertical slice of `modules/cad`: safely reading a `.dxf` floor plan (including real-world non-standard DXFs) into pure domain objects without invoking any LLM (0 tokens).

## 2. Scope

### In Scope
1. **Shared Configuration & Security Limits (`src/ductia/shared/`)**
   - `Settings` loaded via `pydantic-settings` (`app_name`, `version`, `env`, `max_dxf_size_bytes`, `max_dxf_entities`).
   - Base domain error hierarchy (`DuctiaError`, `CadValidationError`, `CadReadError`).
2. **HTTP Health Endpoint (`src/ductia/main.py`)**
   - `GET /health` returning `200 OK` with `{"status": "ok", "service": "ductia", "version": "0.1.0"}`.
3. **Pure CAD Domain (`src/ductia/modules/cad/domain/models.py`)** — Python stdlib only
   - `CadUnits(StrEnum)`: supported DXF `$INSUNITS` (`MILLIMETERS`, `CENTIMETERS`, `METERS`, `UNITLESS`, `OTHER`), `from_insunits(code)`, and `to_meters_factor` (`0.001`, `0.01`, `1.0`, or `None`).
   - `BoundingBox` (frozen `@dataclass`): `min_x`, `min_y`, `max_x`, `max_y` with invariants (`max_x >= min_x`, `max_y >= min_y`) and computed `width`, `height`.
   - `LayerSummary` (frozen `@dataclass`): `name`, `entity_count`, `entity_types` (`frozenset[str]`).
   - `Room` (frozen `@dataclass`): `id`, `name`, `layer`, `area_m2`, `perimeter_m`, `vertices_count`, `labels` (`tuple[str, ...]`) with invariants (`id`/`name` non-empty, `area_m2 > 0`, `perimeter_m > 0`, `vertices_count >= 3`).
   - `FloorPlan` (frozen `@dataclass`): `source_name`, `dxf_version`, `declared_units`, `effective_units`, `total_entities`, `layers`, `rooms`, `texts`, `bounding_box`, `warnings`, with computed properties (`total_area_m2`, `room_count`, `is_scale_confirmed`).
   - `DxfSecurityLimits` (frozen `@dataclass`): `max_file_size_bytes` (default 25 MiB), `max_entity_count` (default 200,000), with `validate_file_size()` and `validate_entity_count()`.
4. **Outbound Port (`src/ductia/modules/cad/ports/floor_plan_reader.py`)**
   - `FloorPlanReader(Protocol)`:
     `read_from_path(path: Path, limits: DxfSecurityLimits, units_override: CadUnits | None = None) -> FloorPlan`.
5. **Outbound Adapter (`src/ductia/modules/cad/adapters/outbound/cad/`)**
   - `EzdxfFloorPlanReader` using `ezdxf` + `shapely`:
     - Validates file existence, `.dxf` extension, and `DxfSecurityLimits` (size before parsing, entity count before geometry).
     - Loads standard DXFs via `ezdxf.readfile()`, with deterministic in-memory recovery fallback (never mutating source files) for malformed R12/LWPOLYLINE subclass issues, recording recovery notices in `FloorPlan.warnings`.
     - Extracts DXF version, `$INSUNITS`, layer summaries, text annotations (`TEXT`/`MTEXT`), and drawing bounding box.
     - Detects `$INSUNITS` vs coordinate scale mismatches (e.g., header declares millimeters while apartment spans `12 x 9` meters) and records a clear warning for *Project Facts*.
     - Extracts rooms deterministically via:
       - Wall-network polygonization (`shapely.ops.unary_union` + `polygonize`) on wall layers (`*WALL*`, `*MURO*`, `*TABIQUE*`), filtering out thin wall cavities (`min_dim < 0.6 m`) and assigning contained text labels.
       - Closed room polylines on room/space layers (`*ROOM*`, `*SPACE*`, `*ESTANCIA*`, `*AREA*`), ignoring furniture layers (`*FURN*`, `*MOB*`).
     - Warns when a single enclosed polygon contains multiple room labels (e.g., missing partition wall).
6. **Application Use Case (`src/ductia/modules/cad/application/`)**
   - `InspectFloorPlan`: orchestrates reading a DXF through `FloorPlanReader` with `DxfSecurityLimits` and optional `units_override`.

### Temporary Onboarding Convention (Cleanup Required)
- During initial learning sessions, key classes in `src/ductia/` include temporary Spanish explanatory comments tagged with `# NOTE(learning-es):`.
- **Cleanup criterion:** Remove all `# NOTE(learning-es):` comments once the developer is fully comfortable with the codebase architecture (verify via `grep -rn "NOTE(learning-es)" src/` returning zero matches).

### Out of Scope (Deferred to Later Specs)
- Visual PNG/SVG rendering (Issue #3).
- Radiant HVAC circuit routing and Spanish regulatory calculations (Issue #4).
- PostgreSQL persistence, S3 uploads, and LLM agent (Issues #4–#5).
- HTTP multipart upload endpoint for DXF files (will build on `InspectFloorPlan` in a follow-up spec).

## 3. Edge Cases & Error Handling

- **Missing file or non-`.dxf` extension:** raise `CadValidationError`.
- **Oversized file (`size > max_file_size_bytes` or empty file):** reject before parsing with `CadValidationError`.
- **Corrupted/non-DXF file:** catch `ezdxf.DXFError` / `OSError` and raise `CadReadError`.
- **Malformed R12 DXF with `LWPOLYLINE` missing `AcDbPolyline` subclass:** recover in-memory via `ezdxf.recover.read()` and record a warning.
- **Entity explosion (`total_entities > max_entity_count`):** abort and raise `CadValidationError`.
- **Unit mismatch or unitless DXF (`$INSUNITS == 0`):** never fabricate silent assumptions; set `is_scale_confirmed == False` and emit a warning so *Project Facts* asks the technician to confirm units.
- **Multiple room texts inside one enclosed space:** keep the polygon, combine/preserve all labels in `Room.labels`, and emit a warning.
- **Self-intersecting or degenerate polylines:** handle safely with `shapely` without crashing.

## 4. Acceptance Criteria

- [x] `GET /health` returns HTTP 200 and expected JSON payload (verified via FastAPI `TestClient`).
- [ ] `modules/cad/domain/` contains zero imports from `fastapi`, `pydantic`, `ezdxf`, or `shapely`.
- [ ] Unit tests cover all domain invariants (`CadUnits`, `BoundingBox`, `Room`, `FloorPlan`, `DxfSecurityLimits`).
- [ ] Integration tests generate synthetic `.dxf` fixtures via `ezdxf` and verify room extraction (both wall-line polygonization and explicit room polylines), `area_m2`, `perimeter_m`, unit mismatch warnings, and security limit rejections.
- [ ] `InspectFloorPlan` successfully inspects `samples/floor-plan-apartment.dxf` and accurately extracts the enclosed spaces (~98.75 m² net across `KITCHEN`, `LIVING`, `BEDROOM 1`, `BEDROOM 2 / BATH`) plus expected warnings.
- [ ] `uv run pytest` and `uv run ruff check .` pass with zero errors.
- [ ] *(Post-onboarding cleanup)* All temporary `# NOTE(learning-es):` comments removed before production release.
