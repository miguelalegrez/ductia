# Ductia CAD Worker (`services/cad-worker`)

Isolated stateless Python 3.12 geometry & DXF worker powered by `ezdxf` and `shapely`.
- No database access, no LLM API keys, strict file-size and entity-count security limits.
- Run locally: `uv run uvicorn ductia.main:app --host 127.0.0.1 --port 8001 --reload`
- Quality gates: `uv run pytest` and `uv run ruff check .`
