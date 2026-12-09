FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install uv for fast deterministic lockfile sync
COPY --from=ghcr.io/astral-sh/uv:0.7 /uv /usr/local/bin/uv

COPY pyproject.toml uv.lock .python-version README.md ./
COPY src ./src

RUN uv sync --frozen --no-dev

# Run as unprivileged user (CAD worker has no DB or LLM secrets)
RUN useradd --create-home --shell /bin/bash worker && chown -R worker:worker /app
USER worker

EXPOSE 8001

CMD ["uv", "run", "--no-sync", "uvicorn", "ductia.main:app", "--host", "0.0.0.0", "--port", "8001"]
