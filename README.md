# Async Payment Processing Service

Asynchronous payment microservice built with **FastAPI**, **SQLAlchemy 2.0 (async)**, **PostgreSQL**, **RabbitMQ (FastStream)**, and **Alembic**, organized using **DDD + Clean Architecture**.

## Project structure

```
src/
    domain/          # Pure business logic (Payment aggregate, value objects, events)
    application/     # Use cases + ports (interfaces)
    infrastructure/  # Adapters: SQLAlchemy, FastStream, httpx, emulated gateway
    presentation/    # FastAPI app, schemas, auth
    composition/     # Entrypoints (api_main, consumer_main)
```

Reliability primitives:
- **Outbox pattern** - payment + event row persisted in one transaction; relay loop publishes to RabbitMQ.
- **Idempotency** — unique DB index on `idempotency_key`; duplicate POSTs return the original payment.
- **DLQ** - `payments.new` and `payments.processed` declared with `x-dead-letter-exchange` → `payments.dlq`.
- **Retries** — webhook delivery uses tenacity exponential backoff (3 attempts).

## Setup

Copy the env template and populate secrets — both `.env` and `secrets/*` are gitignored:

```bash
cp .env.example .env
echo -n "$(openssl rand -hex 16)" > secrets/api_key.txt
echo -n "$(openssl rand -hex 16)" > secrets/postgres_password.txt
```

Then source `.env` so `$API_KEY` is available to the shell for curl examples:

```bash
set -a && . ./.env && set +a
export API_KEY="$(cat secrets/api_key.txt)"
```

## Run

```bash
docker compose up --build
```

Starts `postgres`, `rabbitmq` (UI on `:15672`), `api` (`:8000`), `consumer`. Migrations run on `api` startup.

## Examples

Create a payment:

```bash
curl -X POST http://localhost:8000/api/v1/payments \
  -H "X-API-Key: $API_KEY" \
  -H 'Idempotency-Key: demo-1' \
  -H 'Content-Type: application/json' \
  -d '{
    "amount": "12.34",
    "currency": "USD",
    "description": "demo",
    "metadata": {"order": "A1"},
    "webhook_url": "https://webhook.site/your-uuid"
  }'
```

Response: `202 Accepted` with `payment_id`, `status: pending`, `created_at`.

Fetch payment:

```bash
curl http://localhost:8000/api/v1/payments/<payment_id> -H "X-API-Key: $API_KEY"
```

Within ~5s the consumer transitions the payment to `succeeded` (90%) or `failed` (10%) and dispatches the webhook.

## Tests

```bash
docker compose exec api python -m pytest tests/ -v
```

Tests cover domain invariants, use cases, repositories, gateway, webhook retries, outbox relay, and the HTTP API.

## Configuration

All configuration is sourced from `.env` (non-secret) and Docker secrets (sensitive). See [.env.example](.env.example) for the full list of variables and [src/infrastructure/config.py](src/infrastructure/config.py) for how they are loaded.

| Variable | Where | Notes |
|---|---|---|
| `API_KEY` | `secrets/api_key.txt` | Mounted as `/run/secrets/api_key` |
| `POSTGRES_PASSWORD` | `secrets/postgres_password.txt` | Mounted as `/run/secrets/postgres_password` |
| `POSTGRES_USER` / `POSTGRES_DB` / `POSTGRES_HOST` / `POSTGRES_PORT` | `.env` | Non-sensitive connection parts |
| `RABBITMQ_URL` | `.env` | Broker URL |
| `LOG_LEVEL` | `.env` | App log level |
