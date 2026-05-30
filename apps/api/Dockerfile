FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml ./
COPY sbp_api ./sbp_api
COPY alembic ./alembic
COPY alembic.ini ./

RUN uv pip install --system --no-cache .

EXPOSE 8000

# Run migrations then start. In production a separate deploy job runs `alembic upgrade head`
# with rollback, so this entrypoint just starts the server.
CMD ["uvicorn", "sbp_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
