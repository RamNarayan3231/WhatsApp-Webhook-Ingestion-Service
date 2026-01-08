import hmac, hashlib, json

def sign(secret, body):
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()

def test_webhook(client, env):
    body = json.dumps({
        "message_id": "m1",
        "from": "+919876543210",
        "to": "+14155550100",
        "ts": "2025-01-15T10:00:00Z",
        "text": "Hello"
    }).encode()

    sig = sign(env["WEBHOOK_SECRET"], body)

    r = client.post("/webhook", data=body, headers={"X-Signature": sig})
    assert r.status_code == 200

    r2 = client.post("/webhook", data=body, headers={"X-Signature": sig})
    assert r2.status_code == 200
