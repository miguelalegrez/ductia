# Spec 002: Ductia Beta v0.1 — Deterministic Radiant Ceiling Pre-Design End-to-End

- **Status:** Active (Beta v0.1)
- **Issues:** #2, #3, #4
- **Modules:** `shared`, `modules/cad`, `modules/radiant`, `web`
- **Related ADR:** [ADR-0001](../adr/0001-architecture-security-and-finops.md)

## 1. Goal

Deliver a testable, 100% deterministic (**0 LLM tokens**) Beta v0.1 web application running on `http://localhost:8000` that takes a real architectural `.dxf` floor plan through the complete Ductia MVP #1 workflow:
1. Upload and validate `.dxf` (with `DxfSecurityLimits`, malformed R12/LWPOLYLINE recovery, XREF detection, UTM detection, and `$INSUNITS` mismatch detection).
2. Review/confirm layer semantic mapping, drawing units, and *Project Facts* (CTE climate zone, water/ambient temperatures, relative humidity, connection strip, target active coverage, room inclusion).
3. Run deterministic Spanish radiant ceiling engineering engine (RKS panel catalog + real EN 14240 / EN 14037 lab curves + Shapely column panel optimizer + ≤12 m² hydraulic circuit grouping + Magnus dew-point & RITE/CTE compliance checks).
4. Inspect an interactive overlaid **SVG floor plan preview** + **Result Cards** (m², active %, heating/cooling W, circuits, pressure drop, RITE/CTE citations & warnings).
5. Download a clean, new `.dxf` file (`DUCTIA_<name>.dxf`) preserving original drawing coordinates with `DUCTIA_*` layers (`DUCTIA_PANEL_2000`, `DUCTIA_PANEL_1000`, `DUCTIA_PANEL_500`, `DUCTIA_PANEL_600`, `DUCTIA_CIRCUITS`, `DUCTIA_TEXTS`, `DUCTIA_REVISION`) ready to paste into AutoCAD (`_COPYBASE` / `_PASTECLIP` at `0,0`).

## 2. Engineering Rules (Validated Field Data — Zero Hallucination)

### 2.1 Panel Catalog & Certified Lab Curves
- **Gypsum board EPS 25 mm** (`2000x1200`, `1000x1200`, `500x1200` mm):
  - Heating (EN 14037, report `23.58.KTO.008`): $\Phi = 3.511 \cdot \Delta T^{1.073}\text{ W/m}^2$ active (71.1 W/m² at $\Delta T = 16.5\text{ K}$).
  - Cooling (EN 14240, report `23.58.KTO.007`): $P_a = 5.114 \cdot \Delta\theta^{1.063}\text{ W/m}^2$ active (52.9 W/m² at $\Delta\theta = 9.0\text{ K}$).
  - Pressure drop (report `23.58.KTO.011`, $\Delta p = K \cdot q_m^d\text{ [Pa]}$, $q_m$ in kg/h):
    - `500x1200`: $K = 108.68854,\ d = 1.2748$
    - `1000x1200`: $K = 246.29504,\ d = 1.1785$
    - `2000x1200`: approximated conservatively from `1000x1200` with explicit warning flag (no separate lab test yet).
- **Aluminum bathroom panels** (`600x600` mm, PE-RT 8x1.0 mm):
  - Heating (EN 14037-5:2016): $\Phi = 3.374 \cdot \Delta T^{1.077}\text{ W/m}^2$ active (69.1 W/m² at $\Delta T = 16.5\text{ K}$).
  - Cooling (EN 14240:2004): $P = 4.057 \cdot \Delta\theta^{1.080}\text{ W/m}^2$ active (43.5 W/m² at $\Delta\theta = 9.0\text{ K}$).
  - Pressure drop (report `19.58.EMP.003`): $\Delta p = 24.316 \cdot q_m^{1.475}\text{ [Pa]}$.

### 2.2 Layout & Hydraulic Rules
- **Target active ratio:** 55%–70% of room total area (maximize within range; flag rooms below 55% in `DUCTIA_REVISION`).
- **Connection strip (long side):** 150–300 mm (default 150 mm, configurable in *Project Facts*), left as blind panel space; short sides placed flush (`0 mm`).
- **Window clearance:** 200 mm from walls adjacent to detected windows/glazing; `0 mm` against blind walls.
- **Obstacles & luminaires:** Avoid placing active panels over detected ceiling luminaires/obstacles; flag conflicts in `DUCTIA_REVISION`.
- **Hydraulic circuits (vías):** Max **12.0 m² active area per circuit** (≤5 panels `2000x1200`), 1+ dedicated circuits per room, design flow `3.5 L/min` (`210 kg/h`) standard and `2.0 L/min` (`120 kg/h`) for bathrooms/toilets.
- **Bathroom default:** Heating-only by default (optional toggle in *Project Facts*), using `600x600` panels (or gypsum if configured).

### 2.3 Spanish Normative Checks (BOE RITE / CTE)
- **Interior design conditions (`RITE IT 1.1.4.1.2`, Table 1.4.1.1):** Default RKS conservative criteria `22 °C` winter / `23 °C` summer / `50%` RH, with water `40/37 °C` winter and `13/15 °C` summer.
- **Dew point & condensation (`RITE IT 1.1.4.1.2` + Magnus formula):** Compute exact dew point from indoor summer temperature and RH. Warn whenever supply water temperature is within `1.5 °C` of (or below) dew point and recommend dehumidification + dew-point supply control.
- **Pipe insulation (`RITE IT 1.2.4.2.1`):** Flag required insulation for dual heating/cooling pipes (`25 mm` minimum for Ø≤35 mm at λ=0.040 W/mK + vapor barrier >50 MPa·m²·s/g).
- **Hydraulic balancing & zoning (`RITE IT 1.2.4.2.7`, `IT 1.2.4.3.1`):** Per-circuit flow meters/balancing valves + room thermostat per zone.
- **Mandatory project documentation (`RITE Art. 15`):**
  - `< 5 kW`: no mandatory technical memo/project.
  - `5 kW – 70 kW`: *Memoria Técnica* required (`Art. 15.1 b`).
  - `> 70 kW`: *Proyecto Técnico* signed by competent engineer required (`Art. 15.1 a`).

## 3. REST API Contract (`/api/v1/plans`)

- `POST /api/v1/plans/upload` — Multipart `.dxf` file upload (or `POST /api/v1/plans/load-sample` for built-in demo). Returns `plan_id`, file metadata, detected `declared_units`, `inferred_units`, `is_utm`, `xref_layers`, `layers` (with suggested semantic role), initial `rooms`, and `warnings`.
- `POST /api/v1/plans/{plan_id}/design` — Accepts confirmed `units`, optional `layer_overrides` (wall/room/text/luminaire/window/furniture layers), and `project_facts` (climate zone, temps, RH, connection gap, panel mode, excluded room IDs). Runs deterministic CAD re-extraction (if layer/unit overrides changed) + radiant solver and returns full structured `RadiantDesignResponse`.
- `GET /api/v1/plans/{plan_id}/preview.svg` — Returns `image/svg+xml` vector floor plan with base geometry, room polygons, color-coded panels, circuit numbers, and `DUCTIA_REVISION` markers.
- `GET /api/v1/plans/{plan_id}/export.dxf` — Downloads generated `DUCTIA_<name>.dxf` (original file never modified).

## 4. Architecture & Temporary Comments

- Strict Modular Monolith + Hexagonal rules (`GEMINI.md`, `ADR-0001`).
- Key classes include temporary `# NOTE(learning-es):` Spanish comments for developer onboarding; remove before production release (`grep -rn "NOTE(learning-es)" src/`).

## 5. Acceptance Criteria

- [ ] `AUTOCAD TECHO/` is gitignored and never staged in Git.
- [ ] `modules/cad/domain/` and `modules/radiant/domain/` contain zero external framework/CAD imports.
- [ ] All unit and integration tests pass (`uv run pytest`) and `uv run ruff check .` passes with zero issues.
- [ ] End-to-end verified on both `samples/floor-plan-apartment.dxf` (double-line wall polygonization + R12 recovery + `$INSUNITS` mismatch) and `AUTOCAD TECHO/241029_RR17.dxf` (real UTM multi-floor Spanish house with `0_aux_sup_util` polylines).
- [ ] Web UI on `http://localhost:8000` allows uploading a `.dxf`, adjusting *Project Facts*, inspecting SVG + Result Cards, and downloading a valid `DUCTIA_*.dxf` readable by `ezdxf`.
