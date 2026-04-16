import httpx

from src.presentation.app import create_app


async def _client():
    app = create_app()
    transport = httpx.ASGITransport(app=app)
    return httpx.AsyncClient(transport=transport, base_url="http://test")


HEADERS = {"X-API-Key": "dev-api-key", "Idempotency-Key": "api-k1"}
BODY = {
    "amount": "12.34",
    "currency": "USD",
    "description": "api test",
    "metadata": {"tag": "t"},
    "webhook_url": "https://example.com/h",
}


async def test_create_payment_returns_202():
    async with await _client() as c:
        r = await c.post("/api/v1/payments", headers=HEADERS, json=BODY)
    assert r.status_code == 202
    body = r.json()
    assert body["status"] == "pending"
    assert "payment_id" in body


async def test_missing_api_key_rejected():
    async with await _client() as c:
        r = await c.post(
            "/api/v1/payments", headers={"Idempotency-Key": "k"}, json=BODY
        )
    assert r.status_code in (401, 422)


async def test_wrong_api_key_unauthorized():
    async with await _client() as c:
        r = await c.post(
            "/api/v1/payments",
            headers={"X-API-Key": "wrong", "Idempotency-Key": "api-k2"},
            json=BODY,
        )
    assert r.status_code == 401


async def test_missing_idempotency_header_rejected():
    async with await _client() as c:
        r = await c.post("/api/v1/payments", headers={"X-API-Key": "dev-api-key"}, json=BODY)
    assert r.status_code == 422


async def test_invalid_currency_rejected():
    async with await _client() as c:
        r = await c.post(
            "/api/v1/payments",
            headers={"X-API-Key": "dev-api-key", "Idempotency-Key": "bad-cur"},
            json={**BODY, "currency": "JPY"},
        )
    assert r.status_code == 422


async def test_non_positive_amount_rejected():
    async with await _client() as c:
        r = await c.post(
            "/api/v1/payments",
            headers={"X-API-Key": "dev-api-key", "Idempotency-Key": "bad-amt"},
            json={**BODY, "amount": "0"},
        )
    assert r.status_code == 422


async def test_idempotent_post_returns_same_payment():
    headers = {"X-API-Key": "dev-api-key", "Idempotency-Key": "idem-same"}
    async with await _client() as c:
        r1 = await c.post("/api/v1/payments", headers=headers, json=BODY)
        r2 = await c.post("/api/v1/payments", headers=headers, json=BODY)
    assert r1.status_code == 202 and r2.status_code == 202
    assert r1.json()["payment_id"] == r2.json()["payment_id"]


async def test_get_unknown_payment_404():
    async with await _client() as c:
        r = await c.get(
            "/api/v1/payments/00000000-0000-0000-0000-000000000000",
            headers={"X-API-Key": "dev-api-key"},
        )
    assert r.status_code == 404


async def test_get_payment_roundtrip():
    async with await _client() as c:
        created = await c.post(
            "/api/v1/payments",
            headers={"X-API-Key": "dev-api-key", "Idempotency-Key": "rt-1"},
            json=BODY,
        )
        pid = created.json()["payment_id"]
        got = await c.get(f"/api/v1/payments/{pid}", headers={"X-API-Key": "dev-api-key"})
    assert got.status_code == 200
    assert got.json()["payment_id"] == pid
