# Ductia

Automated CAD (`.dxf`) pre-design engine for building MEP installations tailored 100% to Spanish regulations (**RITE**, **CTE**, **UNE-EN 1264**, **EN 14240/14037**).

## Production Hybrid Architecture (ADR-0002)

```text
[ apps/web (Angular 19 + Signals) :4200 ] ──▶ [ services/core-api (Java 21 · Spring Boot 3.5 · Spring AI Gemini) :8088 ]
                                                           │
                                                           ├──▶ [ services/cad-worker (Python 3.12 · ezdxf · shapely) :8001 ]
                                                           └──▶ [ PostgreSQL 16 + pgvector :5432 ]
```

- **`services/core-api/` (Java 21 + Spring Boot 3.5 + Maven + Spring AI):**
  - Public REST API (`/api/v1/plans/*`, `/api/v1/finops/usage`, `/health`) and Beta Web UI.
  - Pure Java 21 Spanish normative domain (`modules/radiant/domain/`: EN 14037/14240 curves, Magnus dew point, BOE RITE checks).
  - Centralized `LLMGateway` (`modules/assistant/`) with **Spring AI + Google Gemini**, 3-tier hard token/EUR caps, prompt-injection fencing, and `0-token` deterministic default.
- **`services/cad-worker/` (Python 3.12 + `uv` + FastAPI + `ezdxf` + `shapely`):**
  - Isolated stateless CAD container (no DB access, no LLM API keys, strict memory limits).
  - Untrusted `.dxf` validation (`DxfSecurityLimits`), R12 recovery, XREF/UTM detection, I00 back-to-back panel optimizer, vector SVG preview, and `DUCTIA_*` DXF export.

## Quickstart (Local)

1. Start CAD worker (`:8001`):
   ```bash
   cd services/cad-worker && uv run uvicorn ductia.main:app --host 127.0.0.1 --port 8001 --reload
   ```
2. Start Spring Boot Core API (`:8088`):
   ```bash
   mvn -f services/core-api/pom.xml spring-boot:run
   ```
3. Start Angular 19 Frontend (`:4200`, proxied to Spring Boot `:8088`):
   ```bash
   cd apps/web && npm start
   ```
4. Open `http://localhost:4200`.
5. *(Optional)* Enable Google Gemini *"Habla con el plano"*:
   ```bash
   GEMINI_API_KEY=<your_key> DUCTIA_AI_CHAT_MODEL=google-genai mvn -f services/core-api/pom.xml spring-boot:run
   ```
6. Or run the full 4-container stack (Angular + Spring Boot + CAD Worker + PostgreSQL `pgvector`) via Docker:
   ```bash
   docker compose up --build
   ```

## Quality Gates
- Python CAD Worker: `cd services/cad-worker && uv run pytest && uv run ruff check .`
- Java Core API: `mvn -f services/core-api/pom.xml test`
- Angular Frontend: `cd apps/web && npm run build`
