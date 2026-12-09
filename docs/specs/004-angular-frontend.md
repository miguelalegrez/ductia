# Spec 004: Angular 19 Standalone Frontend (`apps/web`)

- **Status:** Active
- **Modules / Apps:** `apps/web` (Angular 19 + TypeScript + Signals + SCSS), `services/core-api` (CORS)
- **Related ADRs:** [ADR-0001](../adr/0001-architecture-security-and-finops.md), [ADR-0002](../adr/0002-spring-boot-core-and-python-cad-worker.md)

## 1. Goal

Replace the temporary static HTML page with a maintainable, modular **Angular 19** frontend (`apps/web/`) using Standalone Components and Angular Signals, connected cleanly to `services/core-api` (`http://localhost:8088`) via typed `HttpClient` services and a dev proxy (`proxy.conf.json`).

## 2. Architecture (`apps/web/src/app/`)

- `core/models/plan.models.ts`: Strict TypeScript interfaces mirroring Spring Boot `/api/v1/plans/*`, `/api/v1/finops/usage`, and `/health` DTOs.
- `core/services/ductia-api.service.ts`: Single HTTP gateway for DXF upload, sample load, radiant design, SVG preview, DXF export URL, Gemini assistant Q&A, and FinOps usage.
- `features/workspace/`:
  - `workspace.component`: Signal-based state coordinator (tracks `inspect`, `design`, `stale`, `finops`, `sidebarCollapsed`, `loading`, `error`).
  - `components/project-sidebar`: Drag & drop `.dxf` upload, demo button, drawing units selector, layer role confirmation table, room checklist, and *Project Facts* form.
  - `components/cad-viewer`: Full-height/full-width interactive vector SVG viewport with smooth macOS trackpad & pinch zoom, cursor-centered zoom, drag pan, double-click zoom, collapsible sidebar toggle, fullscreen toggle (`Esc` to exit), and live layer toggles (`arch`, `rooms`, `panels`, `connections`, `circuits`, `labels`, `revision`).
  - `components/results-panel`: KPI cards + tabs (*Estancias y despiece*, *Vías hidráulicas*, *Normativa RITE / CTE*, *Habla con el plano (Gemini)* with FinOps meter, *Cómo pegar en AutoCAD*).

## 3. Acceptance Criteria

- [ ] `apps/web` builds cleanly with zero TypeScript or Angular template errors (`npm run build`).
- [ ] Dev proxy (`proxy.conf.json`) routes `/api` and `/health` to `http://127.0.0.1:8088` cleanly on `http://localhost:4200`.
- [ ] Full flow verified live on `http://localhost:4200` → Spring Boot `:8088` → Python CAD Worker `:8001`.
- [ ] Production `Dockerfile` + `nginx.conf` wired into root `docker-compose.yml`.
- [ ] Temporary `// NOTE(learning-es):` comments added on key Angular classes for onboarding.
