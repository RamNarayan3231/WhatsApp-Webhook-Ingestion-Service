from fastapi import FastAPI, Request, HTTPException, Query
from pydantic import BaseModel, Field, validator
import re, hmac, hashlib, uuid, time
from datetime import datetime
from app.config import DATABASE_URL, WEBHOOK_SECRET
from app.storage import get_connection, insert_message
from app.models import init_db
from app.logging_utils import log_event
from app import metrics

app = FastAPI()

conn = get_connection(DATABASE_URL)
init_db(conn)

E164 = re.compile(r"^\+[0-9]+$")

class WebhookMessage(BaseModel):
    message_id: str = Field(..., min_length=1)
    from_: str = Field(..., alias="from")
    to: str
    ts: str
    text: str | None = Field(None, max_length=4096)

    @validator("from_", "to")
    def valid_msisdn(cls, v):
        if not E164.match(v):
            raise ValueError("invalid msisdn")
        return v

    @validator("ts")
    def valid_ts(cls, v):
        if not v.endswith("Z"):
            raise ValueError("invalid timestamp")
        return v

def verify_sig(secret, body, sig):
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sig)

@app.middleware("http")
async def middleware(request: Request, call_next):
    start = time.time()
    request_id = str(uuid.uuid4())
    response = await call_next(request)
    latency = int((time.time() - start) * 1000)
    metrics.observe_latency(latency)
    metrics.observe_http(request.url.path, response.status_code)
    log_event(
        request_id=request_id,
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        latency_ms=latency
    )
    return response

@app.post("/webhook")
async def webhook(request: Request):
    raw = await request.body()
    sig = request.headers.get("X-Signature")
    if not sig or not verify_sig(WEBHOOK_SECRET, raw, sig):
        metrics.observe_webhook("invalid_signature")
        raise HTTPException(401, detail="invalid signature")

    try:
        msg = WebhookMessage.model_validate_json(raw)
    except Exception:
        metrics.observe_webhook("validation_error")
        raise

    created = insert_message(conn, msg)
    metrics.observe_webhook("created" if created else "duplicate")

    log_event(
        message_id=msg.message_id,
        dup=not created,
        result="created" if created else "duplicate"
    )
    return {"status": "ok"}

@app.get("/messages")
def list_messages(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    from_: str | None = Query(None, alias="from"),
    since: str | None = None,
    q: str | None = None
):
    filters = []
    params = {}
    if from_:
        filters.append("from_msisdn = :from")
        params["from"] = from_
    if since:
        filters.append("ts >= :since")
        params["since"] = since
    if q:
        filters.append("lower(text) LIKE '%' || lower(:q) || '%'")
        params["q"] = q

    where = "WHERE " + " AND ".join(filters) if filters else ""
    total = conn.execute(f"SELECT COUNT(*) FROM messages {where}", params).fetchone()[0]

    rows = conn.execute(f"""
        SELECT * FROM messages
        {where}
        ORDER BY ts ASC, message_id ASC
        LIMIT :limit OFFSET :offset
    """, {**params, "limit": limit, "offset": offset}).fetchall()

    return {
        "data": [dict(r) for r in rows],
        "total": total,
        "limit": limit,
        "offset": offset
    }

@app.get("/stats")
def stats():
    total = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
    senders = conn.execute("SELECT COUNT(DISTINCT from_msisdn) FROM messages").fetchone()[0]
    per_sender = conn.execute("""
        SELECT from_msisdn as from, COUNT(*) as count
        FROM messages
        GROUP BY from_msisdn
        ORDER BY count DESC
        LIMIT 10
    """).fetchall()
    minmax = conn.execute("SELECT MIN(ts), MAX(ts) FROM messages").fetchone()

    return {
        "total_messages": total,
        "senders_count": senders,
        "messages_per_sender": [dict(r) for r in per_sender],
        "first_message_ts": minmax[0],
        "last_message_ts": minmax[1]
    }

@app.get("/health/live")
def live():
    return {"status": "alive"}

@app.get("/health/ready")
def ready():
    if not WEBHOOK_SECRET:
        raise HTTPException(503)
    conn.execute("SELECT 1")
    return {"status": "ready"}

@app.get("/metrics")
def metrics_endpoint():
    return metrics.render()
