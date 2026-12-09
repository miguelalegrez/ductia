# Spec 003: Spring Boot 3.5 Core API, Pure Java RITE Domain, and Spring AI (Google Gemini) FinOps Assistant

- **Status:** Active
- **Issues:** #4, #5
- **Services:** `services/core-api` (Java 21 / Spring Boot 3.5 / Spring AI), `services/cad-worker` (Python 3.12 / ezdxf / shapely)
- **Related ADRs:** [ADR-0001](../adr/0001-architecture-security-and-finops.md), [ADR-0002](../adr/0002-spring-boot-core-and-python-cad-worker.md)

## 1. Goal

Deliver the production-grade Hybrid Monorepo architecture:
1. Package the validated Python CAD engine as an isolated internal service (`services/cad-worker`, port `8001`, Dockerfile, 49 tests green).
2. Build `services/core-api` (Java 21 + Spring Boot 3.5 + Maven + Hexagonal Architecture, port `8080`) serving the Beta Web UI and public `/api/v1/plans/*` API backed by `CadWorkerPort` (`RestClient`).
3. Implement the pure Java 21 Spanish radiant HVAC regulatory domain (`modules/radiant/domain/`: EN 14240/14037 curves, Magnus dew point, BOE RITE checks — zero Spring/framework imports).
4. Implement `modules/assistant/` powered by **Spring AI + Google Gemini** (`spring-ai-starter-model-google-genai`) with production FinOps controls:
   - Centralized `LLMGateway` port + `TokenBudgetPolicy` enforcing **3-Tier Hard Caps** (per request, per plan/credit, per tenant/month).
   - `TokenLedger` recording `promptTokens`, `completionTokens`, `totalTokens`, and estimated EUR cost per `tenantId`, `planId`, and `feature`.
   - Prompt-injection defense wrapping extracted CAD room names/warnings as untrusted data blocks.
   - **Zero-Token Default:** Application starts and runs the full CAD + radiant workflow cleanly with **0 tokens** even when `GEMINI_API_KEY` is not configured.
   - `POST /api/v1/plans/{planId}/ask` (*"Talk to the plan"*) + `GET /api/v1/finops/usage` endpoint for live token/cost visibility in the UI.
5. Provide `docker-compose.yml` wiring PostgreSQL 16 (`pgvector/pgvector:pg16`), `cad-worker`, and `core-api`.

## 2. REST API Contract (`services/core-api`, Port `8080`)

- `GET /health` → `{"status":"ok","service":"ductia-core-api","cadWorker":"up|down","llmEnabled":true|false}`
- `GET /` → Interactive Ductia Beta Web UI (including *"Habla con el plano"* panel & live FinOps token meter).
- `POST /api/v1/plans/upload` → Validates `.dxf` size/extension (`DxfSecurityLimits`), forwards to `CadWorkerPort`, caches summary context in core-api for assistant Q&A.
- `POST /api/v1/plans/load-sample` → Loads demo floor plan via `CadWorkerPort`.
- `POST /api/v1/plans/{planId}/design` → Orchestrates layout via `CadWorkerPort` + validates/augments RITE compliance via Java pure domain, caches compact `FloorPlanSummary` (< 2k tokens) for assistant.
- `GET /api/v1/plans/{planId}/preview.svg` → Proxies vector SVG preview.
- `GET /api/v1/plans/{planId}/export.dxf` → Streams clean `DUCTIA_*.dxf` download.
- `POST /api/v1/plans/{planId}/ask` → Invokes `AskPlanAssistantUseCase` (Spring AI Google Gemini + FinOps 3-tier caps + prompt-injection fence). Returns answer, tokens used, estimated cost EUR, remaining plan budget.
- `GET /api/v1/finops/usage` → Returns current token/cost ledger metrics per tenant and plan.

## 3. Acceptance Criteria

- [ ] `services/cad-worker`: `uv run pytest` (49+ tests) and `uv run ruff check .` pass cleanly.
- [ ] `services/core-api`: `mvn test` passes cleanly (domain curves, Magnus dew point, RITE checks, FinOps 3-tier cap rejection, hexagonal domain purity guard, and Web/Controller integration tests).
- [ ] Full flow verified live on `http://localhost:8080` → `cad-worker:8001` with real DXF files (`floor-plan-apartment.dxf` and `241029_RR17.dxf`).
- [ ] `docker-compose.yml` defines `postgres` (`pgvector/pgvector:pg16`), `cad-worker`, and `core-api` with memory limits and clean env config.
- [ ] Temporary `# NOTE(learning-es):` / `// NOTE(learning-es):` comments tracked for post-onboarding cleanup.
