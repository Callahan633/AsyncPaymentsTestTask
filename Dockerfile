FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml ./
RUN pip install --upgrade pip && pip install . pytest pytest-asyncio

COPY src ./src
COPY tests ./tests
COPY alembic.ini ./alembic.ini

EXPOSE 8000

CMD ["uvicorn", "src.composition.api_main:app", "--host", "0.0.0.0", "--port", "8000"]
