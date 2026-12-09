# Spec 005 — Deterministic Equipment Catalog & Technical Room Sizing

- **Status:** Accepted
- **Date:** 2026-12-09
- **Related ADRs:** ADR-0001, ADR-0002
- **Applies to:** `services/core-api/src/main/java/com/ductia/modules/equipment/`, `apps/web/`

## 1. Goal

Expose a 100% deterministic (**0 LLM tokens**) multi-discipline HVAC equipment catalog and sizing engine inside `services/core-api`, built exclusively from real manufacturer datasheets provided in the gitignored `AUTOCAD TECHO/CONTEXT/` technical library:

1. **Radiant-System Dehumidification (`HiDew RO / RV 20–35` — versions A, I, W):**
   - Covers latent load & summer cooling deficit alongside radiant ceiling panels operating at `13/15 °C`.
   - Protects against surface condensation (dew point control + Modbus RS485).
2. **Domestic Hot Water / ACS (`Domusa Teknik HYDREA 150/200/280/280S` R290 & `Climer ECOHEAT EH160/200/260`):**
   - Sized from Spanish **CTE DB-HE 4** residential occupancy inferred from bedrooms detected on the DXF plan (`28 L/day·person` at `60 °C`).
3. **Air Conditioning Support / Alternative (`Ferroli GIADA C Conductos 12–55T` & `GIADA S Split 1×1 9–24`):**
   - Sized from calculated peak sensible/total thermal demand (`kW`), reporting ceiling clearance (`200–300 mm`), static pressure (`up to 160 Pa`), airflow (`m³/h`), and Airzone compatibility (`AZX8GTCGM4`).
4. **Hydronic Technical Room (`Ferco INA50H / INA100H / INA100V`, `IMP PUMPS NMT NEO` 3-way mixing groups, `K-FLEX ST PLUS 25 mm`):**
   - Buffer tank sized for aerothermal minimum inertia volume (`~8–10 L/kW`).
   - Distribution & 3-way motorized mixing group sized from total radiant circuit flow (`m³/h`) and peak circuit pressure drop (`kPa`).
   - Elastomeric pipe insulation verified against **RITE IT 1.2.4.2.1** (`λ40°C ≤ 0.037 W/(m·K)`, `µ = 10,000`, `BL-s2,d0`, `25 mm` for Ø20 dual heating/cooling pipes in false ceilings).

## 2. Hexagonal Architecture & Purity Rules

- `com.ductia.modules.equipment.domain.*` MUST remain 100% framework-free (Java 21 stdlib records, enums, math only — zero Spring, Jackson, JPA, or LLM imports).
- `com.ductia.modules.equipment.application.*` orchestrates DTO-to-domain translation.
- `com.ductia.modules.equipment.adapters.inbound.web.*` exposes:
  - `GET /api/v1/equipment/catalog` — full certified equipment catalog (`application/json;charset=UTF-8`).
  - `POST /api/v1/equipment/recommend` — deterministic equipment sizing from plan design metrics (`application/json;charset=UTF-8`).

## 3. Deterministic Sizing Rules

1. **Dehumidifier (HiDew RO-I primary, RV-I / RO-A alternative):**
   - Target unit count: `1` unit per `~140 m²` conditioned floor area (minimum `1`), matching Spanish multi-floor residential practice (e.g. 1 unit per floor).
   - Select smallest `RO 20/25/30/35 I` whose per-unit total cooling capacity (`1.36 / 1.82 / 2.07 / 2.43 kW`) and dehumidification capacity (`16 / 25 / 28 / 32 L/24h`) best cover `coolingDeficitKw / unitCount` and `areaPerUnit * 0.16 L/(24h·m²)`.
   - Flag `WARNING` if residual cooling deficit remains after dehumidifier cold integration, or if `summerSupplyWaterC - dewPointC < 1.5 K`.
2. **DHW / ACS (CTE DB-HE 4 Table 4.1):**
   - Estimate occupants from detected bedrooms (`<=1 → 1.5`, `2 → 3.0`, `3 → 4.0`, `4 → 5.0`, `5 → 6.0`, `>=6 → bedrooms + 1`). If no bedrooms detected on a residential plan, estimate from area (`max(2, round(area / 35))`).
   - Daily demand at 60 °C: `occupants * 28 L/day`. Required heat-pump tank volume: `ceil(dailyDemand * 1.25)`.
   - Primary recommendation: **Domusa HYDREA** (`150 / 200 / 280 L`, natural refrigerant R290 GWP 3, duplex 2205 stainless steel). Alternative: **Climer ECOHEAT** (`EH160 / EH200 / EH260`).
3. **Air Conditioning (Ferroli GIADA C Conductos primary, GIADA S Split alternative):**
   - Size **GIADA C** for full-load air alternative (`max(coolingDemandKw, heatingDemandKw)` with `1.05` safety factor), splitting into `2` units when peak load exceeds `14.5 kW`.
   - Offer **GIADA S** (`9/12/18/24`) as localized split support sized to cover residual radiant cooling deficit (`coolingDeficitKw`).
4. **Buffer Tank (Ferco INA50H / INA100H / INA100V):**
   - Target minimum buffer volume: `max(50 L, peakDemandKw * 8 L/kW)`. Select `INA50H` (`50 L`) if `<= 6.5 kW`, `INA100H` (wall/horizontal `100 L`, alternative `INA100V` floor vertical) if `<= 14 kW`, or `2 × INA100V` above `14 kW`.
5. **Pump & Mixing Group (IMP PUMPS NMT NEO 3-way mixing):**
   - Compute total flow `Q = totalCircuitFlowLMin * 60 / 1000` (`m³/h`) and required head `H = max(4.0, (maxCircuitPressureDropKpa + 20) / 9.81)` (`m`).
   - Select DN25 (`<= 3.0 m³/h`) or DN32 (`> 3.0 m³/h`) motorized 3-way mixing group (`NMT NEO 25/60`, `25/80`, `25/100`, `32/80`, `32/100`) to protect radiant ceiling supply against condensation.
6. **Pipe Insulation (K-FLEX ST PLUS 25 mm):**
   - Always specify **K-FLEX ST PLUS 25 mm** (DoP `02010106201-0013-CPR-16`, `λ40°C ≤ 0.037 W/(m·K)`, `µ = 10,000`, `BL-s2,d0`) for Ø20 dual-service heating/cooling lines in false ceilings per RITE IT 1.2.4.2.1.

## 4. Frontend Integration (`apps/web`)

- Add a **"Equipos y sala técnica"** tab to `ResultsPanelComponent` following the architectural light studio craft (`gemini-frontend-design`: flat 1px dividers, tabular-nums, sentence case, zero decorative badges).
- Automatically fetch `/api/v1/equipment/recommend` after every radiant design calculation (plus allow overriding bedroom count / system preference cleanly if needed).

## 5. Temporary Learning Comments (`NOTE(learning-es)`)

- Key domain and application classes in `modules/equipment/` may include temporary `# NOTE(learning-es):` / `// NOTE(learning-es):` onboarding comments, tracked for removal once mastered.

## 6. Acceptance Criteria

- Pure domain purity unit test confirms zero framework imports in `com.ductia.modules.equipment.domain`.
- Deterministic unit tests verify sizing outputs for small apartments, multi-floor houses (e.g. 4 bedrooms, ~150 m² like RR17), and high-load plans.
- Web endpoint test confirms UTF-8 Spanish accents and `ñ` in `/api/v1/equipment/recommend` and `/api/v1/equipment/catalog`.
- Angular production build (`npm run build`) and live UI verification on `http://localhost:4200` pass cleanly.
