# ADR-0002: Hybrid Production Architecture — Java 21 (Spring Boot + Spring AI) Core & Python CAD Worker

- **Status:** Accepted (extends ADR-0001)
- **Date:** 2026-12-09
- **Context / Issue:** #4, #5

## Context

After validating Ductia Beta v0.1 against real Spanish architectural `.dxf` drawings (`floor-plan-apartment.dxf`, `241029_RR17.dxf`) with an HVAC engineer, we evaluated moving the entire platform to Java (Spring Boot + Spring AI) to leverage the founding engineer's senior Java/Spring expertise.

Technical evaluation showed a stark asymmetry:
- **Core SaaS, Engineering Rules, Multi-Tenancy, RAG & FinOps:** Java 21 + Spring Boot 3.5 + Spring AI (`PgVectorStore`, `CallAdvisor`, Virtual Threads, Spring Security, Flyway) excels in throughput, maintainability, and team velocity.
- **DXF Parsing/Recovery/Export:** The Java open-source ecosystem lacks a modern maintained equivalent to Python's `ezdxf` (`Kabeja` is dormant and struggles with AutoCAD 2018+ `AC1032` files; `JDXF` is write-only; commercial SDKs like `Aspose.CAD`/`ODA` cost thousands of EUR/year).
- **Security & Scaling Isolation:** Untrusted `.dxf` parsing is CPU/RAM-bound and carries crash/DoS risk; isolating CAD geometry processing outside the main JVM protects API uptime and secrets.

## Decision

Adopt a **2-service Hybrid Monorepo**:

1. **`services/core-api/` (Java 21 + Spring Boot 3.5 + Maven + Spring AI + Google Gemini):**
   - Public REST API (`/api/v1/plans/*`, `/api/v1/assistant/*`, `/health`), Beta Web UI (later Angular), Auth/Multi-tenancy, Projects & *Project Facts*, PostgreSQL 16 + `pgvector` + Flyway.
   - Owns the pure Spanish regulatory domain (`modules/radiant/domain/`: certified EN 14240/14037 panel curves, Magnus dew point, BOE RITE/CTE compliance checks — zero Spring imports).
   - Owns the centralized `LLMGateway` (`modules/assistant/`) built on **Spring AI (`spring-ai-starter-model-google-genai`)** with a FinOps `CallAdvisor` enforcing **3-Tier Hard Token/Cost Caps**, `TokenLedger`, prompt injection guards, and optional `PgVectorStore` RAG.
   - Communicates with `cad-worker` strictly through a Hexagonal outbound port (`CadWorkerPort` → `RestClientCadWorkerAdapter`).

2. **`services/cad-worker/` (Python 3.12 + FastAPI + `ezdxf` + `shapely`):**
   - Stateless, isolated CAD engine container (no database access, no LLM API keys, strict memory/CPU caps).
   - Responsible for untrusted `.dxf` validation (`DxfSecurityLimits`), malformed R12/LWPOLYLINE recovery, XREF/UTM detection, Shapely I00 back-to-back panel layout optimization, vector SVG rendering, and clean `DUCTIA_*` DXF export.

## Consequences

### Positive
- 85% of SaaS product code lives in Java 21 / Spring Boot / Spring AI where development velocity is highest.
- Best-in-class open-source DXF engine (`ezdxf` + `shapely`) retained with zero licensing cost and future `LibreDWG` support in the same isolated worker container.
- Fault isolation and independent horizontal scaling between I/O-bound SaaS API and CPU/RAM-bound CAD workers.

### Negative / Trade-offs
- Local development and deployment run two containers (`core-api` + `cad-worker`) plus PostgreSQL `pgvector` (mitigated via single-command `docker-compose.yml`).

### Guardrails / Verification
- `services/cad-worker` verified via `uv run pytest` + `uv run ruff check .`.
- `services/core-api` verified via `mvn test` (including hexagonal domain purity test and FinOps cap tests).
