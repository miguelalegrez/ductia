# Ductia — Engineering Guidelines (`GEMINI.md`)

Ductia is a B2B SaaS platform for automated CAD (`.dxf`) pre-design of building MEP installations tailored 100% to Spanish regulations (**RITE**, **CTE**, **UNE-EN 1264**, **EN 14240/14037**).

## 1. Architecture (Inviolable Rules — see ADR-0001 & ADR-0002)

- **Hybrid Production Monorepo:**
  - `services/core-api/` — **Java 21 + Spring Boot 3.5 + Maven + Spring AI (Google Gemini)**. Owns public REST API, multi-tenancy, projects/*Project Facts*, Spanish normative domain (`RITE`/`CTE`), PostgreSQL/`pgvector` RAG, and LLM FinOps gateway.
  - `services/cad-worker/` — **Python 3.12 (`uv`) + FastAPI + `ezdxf` + `shapely`**. Isolated stateless worker (no DB access, no LLM keys, strict RAM/CPU limits) dedicated to `.dxf` parsing/recovery, geometric panel layout, SVG preview rendering, and clean `DUCTIA_*` DXF export.
- **Modular Monolith + Hexagonal Architecture inside core modules:**
  - `domain/` MUST remain 100% framework-free (Java stdlib `record`/enums in `core-api`; Python stdlib `@dataclass`/`StrEnum` in `cad-worker`).
  - NEVER import Spring (`org.springframework.*`), JPA, Jackson, FastAPI, Pydantic, `ezdxf`, `shapely`, or LLM SDKs inside `domain/`.
- **Strict Module Boundaries:** Cross-module communication goes through public ports/use cases only.

## 2. Security & Privacy (CAD + Multi-Tenancy + AI)

- **Untrusted DXF Inputs:** Every `.dxf` file MUST pass size, extension, and entity-count limits (`DxfSecurityLimits`) before heavy geometry processing.
- **No Raw User Paths:** Never construct filesystem paths from user-supplied filenames; use generated UUID keys.
- **Client Drawing Confidentiality:** Real architectural `.dxf`/`.dwg` files live in gitignored `samples/`, `data/samples/`, or `AUTOCAD TECHO/` and MUST NEVER be committed to Git. Automated tests use synthetic `.dxf` fixtures generated in code.
- **Tenant Isolation:** Persistence, object storage, and token ledgers enforce strict `tenant_id` scoping.
- **Prompt Injection Defense:** Any text extracted from DXF (`TEXT`, `MTEXT`, room names, layer names) is untrusted data. Never concatenate raw CAD text into system prompts; wrap in explicit untrusted-data fences and never execute mutations without deterministic validation.

## 3. LLM FinOps & Agent Guardrails

- **Zero-Token Default:** CAD parsing, geometry math, Spanish engineering calculations (RITE/CTE/EN 14240/14037), SVG preview, and DXF generation MUST run 100% deterministically (0 LLM tokens).
- **Centralized Gateway (`modules/assistant/`):** All LLM calls go through Spring AI `ChatClient` + `TokenBudgetFinOpsAdvisor` recording `promptTokens`, `completionTokens`, `totalTokens`, and EUR cost per `tenant_id`, `plan_id`, and `feature`.
- **3-Tier Hard Caps:** Enforce hard caps per request, per floor plan/credit, and per tenant/month.
- **Agent Safety:** Mandatory `idempotency_key` on write tools, `MAX_AGENT_STEPS` hard cap, complexity-based model routing (Gemini Flash Tier 1 vs Pro Tier 2), prompt caching, and SHA-256 content-hash caching.

## 4. Workflow & Code Quality

- **Language:** All code, docstrings, comments, commits, specs, and ADRs in **English**.
- **Spec-Driven Development (SDD):** Write or update specs in `docs/specs/` and ADRs in `docs/adr/` before implementing features.
- **Git Branching:** Active development happens on `develop`. Never commit broken code to `main`.
- **Mandatory Quality Gates before every commit:**
  - `services/cad-worker`: `uv run pytest` and `uv run ruff check .`
  - `services/core-api`: `mvn test`
- **Temporary Learning Comments:** Key classes may include temporary Spanish onboarding comments tagged `# NOTE(learning-es):` (Python) or `// NOTE(learning-es):` (Java), tracked in specs and removed once mastered.
