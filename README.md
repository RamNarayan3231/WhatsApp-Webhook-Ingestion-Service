# WhatsApp Webhook Ingestion Service

Containerized Webhook API (FastAPI + SQLite)

## Overview
This project implements a production-style backend service that ingests
WhatsApp-like webhook messages exactly once, validates HMAC signatures,
stores data in SQLite, and exposes analytics, metrics, and health probes.

The service is fully containerized using Docker Compose and follows
12-factor configuration principles.

---

## Tech Stack
- Python 3.11
- FastAPI
- SQLite
- Docker & Docker Compose
- Pydantic
- Prometheus-style metrics

---

## How to Run

### 1. Set environment variables
```bash
export WEBHOOK_SECRET="testsecret"
export DATABASE_URL="sqlite:////data/app.db"

```
### 2. Start the service
```

docker compose up -d --build

```

## Endpoints

### POST /webhook

Ingests inbound messages exactly once.

**Headers**
```
Content-Type: application/json
X-Signature: <hex HMAC-SHA256 of raw request body>

```

**Response**
```
{ "status": "ok" }

```
- Invalid or missing signature → 401
- Invalid payload → 422
- Duplicate message_id → 200 (idempotent)

## GET /messages

List stored messages with pagination and filters.
**Query params:**

- limit (1–100, default 50)
- offset (>=0)
- from
- since
- q

**Ordering:**
```
ORDER BY ts ASC, message_id ASC
```

## GET /stats

Returns message analytics:

- Total messages
- Sender count
- Top senders
- First and last timestamp

### Health Checks

- **GET /health/live** → always 200

- **GET /health/ready** → 200 only if DB is reachable and WEBHOOK_SECRET is set

## GET /metrics

Prometheus-style metrics including:

- http_requests_total
- webhook_requests_total
- latency buckets

### Design Decisions
- HMAC Verification
- Signature is computed over raw HTTP request body bytes
- Uses hmac.compare_digest to prevent timing attacks


**Idempotency**

- Enforced via SQLite PRIMARY KEY (message_id)
- Duplicate inserts handled gracefully

**Pagination**

- total reflects full filtered count (ignores limit/offset)
- Deterministic ordering ensures stable pagination

**Observability**

- Structured JSON logs (1 line per request)
- Prometheus-compatible metrics endpoint

### Development Notes

- SQLite DB stored under Docker volume (/data/app.db)
- No external services used
- Configured entirely via environment variables

### Setup Used

VS Code + Docker Desktop + Copilot + ChatGPT

## **Shutdown**
```
docker compose down -v
```