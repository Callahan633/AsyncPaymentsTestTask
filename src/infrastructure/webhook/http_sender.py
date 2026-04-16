import logging
from typing import Any

import httpx
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.application.ports.webhook_sender import WebhookSender

logger = logging.getLogger(__name__)


class WebhookDeliveryError(Exception):
    pass


class HttpWebhookSender(WebhookSender):
    def __init__(
        self,
        client: httpx.AsyncClient,
        attempts: int = 3,
        timeout_s: float = 5.0,
    ) -> None:
        self._client = client
        self._attempts = attempts
        self._timeout = timeout_s

    async def send(self, url: str, payload: dict[str, Any]) -> None:
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(self._attempts),
            wait=wait_exponential(multiplier=1, min=1, max=10),
            retry=retry_if_exception_type(WebhookDeliveryError),
            reraise=True,
        ):
            with attempt:
                try:
                    response = await self._client.post(
                        url, json=payload, timeout=self._timeout
                    )
                except httpx.HTTPError as exc:
                    logger.warning("webhook %s transport error: %s", url, exc)
                    raise WebhookDeliveryError(str(exc)) from exc
                if response.status_code >= 500 or response.status_code == 429:
                    logger.warning("webhook %s status=%s", url, response.status_code)
                    raise WebhookDeliveryError(f"status={response.status_code}")
                if response.status_code >= 400:
                    logger.error("webhook %s permanent failure: %s", url, response.status_code)
                    raise WebhookDeliveryError(f"permanent status={response.status_code}")
