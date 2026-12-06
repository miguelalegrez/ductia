# ADR-0001: Modular Monolith + Hexagonal Architecture, CAD Security, and LLM FinOps

- **Status:** Accepted
- **Date:** 2026-12-06
- **Context / Issue:** #1

## Context

Ductia is a B2B SaaS platform that automates MEP pre-design over `.dxf` CAD drawings under Spanish regulations (RITE, CTE, UNE-EN 1264), starting with radiant HVAC (MVP #1) and scaling to plumbing, electrical, and fire safety.

Production SaaS systems combining CAD processing and AI agents face four distinct architectural risks:
1. **Domain Coupling:** Mixing CAD libraries (`ezdxf`, `shapely`), web frameworks (FastAPI/Pydantic), ORM tables (SQLAlchemy), and LLM SDKs into engineering rules makes regulatory logic brittle and slow to test.
2. **CPU/Memory Bottlenecks:** Parsing large `.dxf` files and running geometric operations are CPU-bound and can block FastAPI's `asyncio` event loop.
3. **CAD & Multi-Tenant Security:** `.dxf` files contain sensitive client IP and untrusted geometry/text (risking DoS via entity explosion, path traversal, and prompt injection hidden inside `MTEXT`).
4. **LLM Margin Erosion:** Unbounded agent loops, raw CAD context injection, and frontier-model overuse destroy unit economics in a per-plan credit business model.

## Decision

### 1. Modular Monolith with Internal Hexagonal Architecture
We organize `src/ductia/` into vertical **Bounded Contexts** (`modules/cad`, future `modules/radiant`, `modules/projects`, `modules/assistant`) plus a thin `shared/` layer (settings, base errors, security limits).
- Core modules follow **Hexagonal Architecture**: `domain/` (pure Python stdlib only), `ports/` (`typing.Protocol`), `application/` (use cases), and `adapters/` (`inbound/api`, `outbound/cad`, etc.).
- Modules communicate strictly through public ports/use cases, never importing internal modules or persistence models from sibling modules.

### 2. Pragmatic Scalability Path for CAD Workloads
- **MVP (Phases 0–1):** Keep deployment simple as a single process while isolating I/O behind ports (`FloorPlanReader`, future `FileStorage`) and running CPU-bound CAD parsing off the FastAPI event loop.
- **Production Scale (Phases 3–4):** Swap adapters without touching domain logic:
  - Direct client-to-object-storage uploads/downloads via **S3 / R2 Presigned URLs**.
  - Dedicated async worker pool (**Redis + ARQ/Celery**) with memory/CPU caps and Dead Letter Queues (DLQ) for malformed DXFs.
  - PostgreSQL 16 + `pgvector` with mandatory `tenant_id` scoping (and Row-Level Security).

### 3. CAD Security & Privacy Baseline
- Validate every incoming `.dxf` against `DxfSecurityLimits` (max file size, valid DXF header, max entity count, parsing safeguards) before running heavy geometric ops.
- Never trust user filenames for storage paths; isolate real client drawings out of Git (`samples/` gitignored).
- Treat all extracted CAD text as untrusted input when interacting with LLMs; strip/avoid sending PII or raw DXF files to LLM providers.

### 4. LLM FinOps & Agent Guardrails (5 Pillars)
1. **Zero-Token Default:** All DXF parsing, geometry, Spanish engineering math, and DXF export run deterministically in Python (0 tokens).
2. **Centralized `LLMGateway`:** Single outbound port logging `input`, `cached`, `output`, and `reasoning` tokens + cost per `tenant_id`, `project_id`, and `feature`.
3. **3-Tier Hard Caps:** Per request (`MAX_COST_PER_REQUEST`), per floor plan/credit, and per tenant/month.
4. **Complexity-Based Model Routing:** Cheap Tier 1 models for classification/normalization; Tier 2 reasoning models only for complex multi-normative queries or low-confidence fallback.
5. **Context Discipline & Caching:** Strict token budgets (`FloorPlanSummary` < 2k tokens), static prefixes first for prompt caching, top-K bounded RAG (3–5 chunks), SHA-256 content-hash result caching, `idempotency_key` on write tools, and `MAX_AGENT_STEPS` hard cap.

## Alternatives Considered

- **Microservices from Day 1:** Rejected due to excessive operational overhead, distributed debugging cost, and premature network boundaries for a solo/small team MVP.
- **Flat Layered Architecture (no modules, Pydantic/ezdxf everywhere):** Rejected because adding new MEP disciplines (plumbing, electrical) and testing Spanish engineering rules deterministically would become tightly coupled to frameworks and I/O.

## Consequences

### Positive
- Fast unit tests (< 100 ms) for geometry models and Spanish regulatory math with zero external dependencies.
- Clean extraction path to async CAD workers, S3 storage, and multiple MEP disciplines.
- Predictable gross margins per floor plan credit and defense-in-depth against malicious `.dxf` files.

### Negative / Trade-offs
- Slight upfront boilerplate (ports, DTO-to-domain mapping) compared to a flat FastAPI script.
- Requires discipline to avoid cross-module internal imports.

### Guardrails / Verification
- Documented as inviolable rules in `GEMINI.md`.
- Enforced via unit tests for `DxfSecurityLimits` and domain invariants, plus code review and `ruff` checks.
