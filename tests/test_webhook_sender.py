import httpx
import pytest

from src.infrastructure.webhook.http_sender import HttpWebhookSender, WebhookDeliveryError


def _client(handler):
    transport = httpx.MockTransport(handler)
    return httpx.AsyncClient(transport=transport)


async def test_webhook_success_first_try():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(200)

    async with _client(handler) as c:
        sender = HttpWebhookSender(c, attempts=3)
        await sender.send("https://example.com/h", {"x": 1})
    assert len(calls) == 1


async def test_webhook_retries_on_5xx_then_succeeds():
    seq = [500, 500, 200]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(seq.pop(0))

    async with _client(handler) as c:
        sender = HttpWebhookSender(c, attempts=3)
        await sender.send("https://example.com/h", {"x": 1})
    assert seq == []


async def test_webhook_raises_after_all_attempts():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503)

    async with _client(handler) as c:
        sender = HttpWebhookSender(c, attempts=3)
        with pytest.raises(WebhookDeliveryError):
            await sender.send("https://example.com/h", {"x": 1})
    assert len(calls) == 3


async def test_webhook_4xx_treated_as_permanent_retry():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(404)

    async with _client(handler) as c:
        sender = HttpWebhookSender(c, attempts=2)
        with pytest.raises(WebhookDeliveryError):
            await sender.send("https://example.com/h", {"x": 1})
    assert len(calls) == 2
