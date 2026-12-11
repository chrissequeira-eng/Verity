# syntax=docker/dockerfile:1
# API image. Build: docker build -t verity-api .
FROM python:3.13-slim

# uv installs the project. Pin a version tag here for fully reproducible builds.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# 1) Dependencies only. This layer is cached until pyproject.toml or the lock file changes.
COPY pyproject.toml README.md ./
COPY uv.lock* ./
RUN uv sync --no-dev --no-install-project

# 2) The project itself.
COPY src ./src
RUN uv sync --no-dev

# Run as a non-root user. Uploaded documents are written under /app/data/documents.
RUN useradd --create-home --uid 10001 verity \
 && mkdir -p /app/data/documents \
 && chown -R verity:verity /app/data
USER verity

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=4)"

# One worker: the one-run-per-thread guard lives in the process's memory.
CMD ["uvicorn", "verity.Api.main:app", "--host", "0.0.0.0", "--port", "8000"]
