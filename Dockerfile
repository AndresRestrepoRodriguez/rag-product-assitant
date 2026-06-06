FROM python:3.12-slim AS build

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY py-src ./py-src
COPY scripts ./scripts
RUN uv sync --frozen --no-dev


FROM python:3.12-slim AS app

RUN useradd --create-home --home /app app
USER app

ENV PATH="/app/.venv/bin:$PATH"

COPY --chown=app:app --from=build /app/.venv /app/.venv
COPY --chown=app:app --from=build /app/py-src /app/py-src
COPY --chown=app:app --from=build /app/scripts /app/scripts

WORKDIR /app

EXPOSE 8000

CMD ["uvicorn", "ecommerce_assistant.server.app:build_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
