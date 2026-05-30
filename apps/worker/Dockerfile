FROM mcr.microsoft.com/playwright/python:v1.48.0-jammy

ENV PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml ./
COPY sbp_worker ./sbp_worker

RUN uv pip install --system --no-cache .

CMD ["python", "-m", "sbp_worker.main"]
