# Ductia — Engineering Guidelines (`GEMINI.md`)

Ductia is a B2B SaaS platform for automated CAD (`.dxf`) pre-design of building MEP installations tailored 100% to Spanish regulations (**RITE**, **CTE**, **UNE-EN 1264**).

## 1. Architecture (Inviolable Rules)

- **Pattern:** Modular Monolith (`src/ductia/modules/<context>/`) with **Hexagonal Architecture** inside core modules (`domain/`, `ports/`, `application/`, `adapters/`).
- **Zero-Framework Domain:** `domain/` MUST use Python standard library only (`@dataclass`, `StrEnum`, `ValueError`, etc.).
  - NEVER import `fastapi`, `pydantic`, `sqlalchemy`, `ezdxf`, `shapely`, or any LLM SDK inside `domain/`.
- **Strict Module Boundaries:** A module MUST NOT import internal models, tables, or adapters from another module. Cross-module communication goes through public ports/use cases only.
- **Ports (`ports/`):** Define contracts with `typing.Protocol`.
- **Adapters (`adapters/`):**
  - `inbound/api/`: FastAPI routers and Pydantic v2 DTOs (boundary validation only).
  - `outbound/cad/`: `ezdxf` and `shapely` integrations.
  - `outbound/persistence/`: SQLAlchemy 2.0 / Alembic models (separated from domain entities).
  - `outbound/llm/`: Centralized `LLMGateway` (no module calls LLM SDKs directly).

## 2. Security & Privacy (CAD + Multi-Tenancy + AI)

- **Untrusted DXF Inputs:** Every `.dxf` file MUST pass size, header, and entity-count limits (`DxfSecurityLimits`) before heavy geometry processing.
- **No Raw User Paths:** Never construct filesystem paths from user-supplied filenames; use generated UUID keys and safe path resolution.
- **Client Drawing Confidentiality:** Real architectural `.dxf` files live in gitignored `samples/` or `data/samples/` and MUST NEVER be committed to Git. Automated tests use synthetic `.dxf` fixtures generated in code.
- **Tenant Isolation:** Production persistence and object storage MUST enforce strict `tenant_id` isolation.
- **Prompt Injection Defense:** Any text extracted from DXF (`TEXT`, `MTEXT`, layer names) is untrusted data. Never concatenate raw CAD text into system prompts or execute mutations without deterministic validation.

## 3. LLM FinOps & Agent Guardrails

- **Zero-Token Default:** CAD parsing, geometry math, Spanish engineering calculations (RITE/CTE/UNE-EN 1264), and DXF generation MUST be 100% deterministic Python (0 LLM tokens).
- **Centralized Gateway:** All LLM calls go through `LLMGateway` recording `input_tokens`, `cached_tokens`, `output_tokens`, `reasoning_tokens`, and cost per `tenant_id`, `project_id`, and `feature`.
- **3-Tier Hard Caps:** Enforce hard caps per request, per floor plan/credit, and per tenant/month.
- **Agent Safety:** Mandatory `idempotency_key` on write tools, `MAX_AGENT_STEPS` hard cap, complexity-based model routing (Tier 1 cheap vs Tier 2 reasoning), prompt caching (static prefixes first), and SHA-256 content-hash caching.

## 4. Workflow & Code Quality

- **Language:** All code, docstrings, comments, commits, specs, and ADRs in **English**.
- **Spec-Driven Development (SDD):** Write or update the spec in `docs/specs/` before implementing features. Record major architectural decisions in `docs/adr/`.
- **Git Branching:** Active development happens on `develop` (or feature branches off `develop`). Never commit broken code to `main`.
- **Runtime & Tooling:** Python **3.12** managed with `uv`.
- **Mandatory Quality Gates before every commit:**
  - `uv run pytest`
  - `uv run ruff check .`
- **Mentoring Mode:** Key domain logic, invariants, and core algorithms are scaffolded with `TODO(human)` markers so the developer implements and owns the core logic step by step.
- **Temporary Learning Comments:** Important classes may include temporary explanatory comments in Spanish tagged with `# NOTE(learning-es):` to aid onboarding. These comments MUST be tracked in specs and removed once the developer masters the module (easily searchable via `grep -rn "NOTE(learning-es)" src/`).
