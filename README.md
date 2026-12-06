# Ductia

Automated CAD (`.dxf`) pre-design engine for building MEP installations tailored 100% to Spanish regulations (**RITE**, **CTE**, **UNE-EN 1264**).

## MVP #1 Scope
Radiant HVAC systems (radiant ceilings / underfloor heating) over architectural `.dxf` floor plans:
1. Deterministic CAD geometry extraction (`ezdxf` + `shapely`)
2. Deterministic Spanish engineering calculation engine (zero LLM tokens)
3. Visual preview + regulatory citations (RAG with PostgreSQL + `pgvector`)
4. Conversational review (*"Talk to the plan"*) with strict FinOps & agent guardrails
5. Clean layered `.dxf` export (`DUCTIA_*`) ready for AutoCAD

## Architecture
- **Modular Monolith** (`src/ductia/modules/<context>/`) with **Hexagonal Architecture** inside core modules (`domain/`, `ports/`, `application/`, `adapters/`).
- **Zero-Token Default**: geometry, engineering math, and DXF generation are deterministic Python; LLMs live behind a centralized gateway with token budgets.
- **Spec-Driven Development (SDD)**: see `docs/specs/` and `docs/adr/`.

## Development
- Python **3.12** managed via `uv`
- Main development branch: `develop`
- Quality gates: `uv run pytest` and `uv run ruff check .`
