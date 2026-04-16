from abc import ABC, abstractmethod
from typing import Any


class WebhookSender(ABC):
    @abstractmethod
    async def send(self, url: str, payload: dict[str, Any]) -> None:
        """Deliver the payload. Raises on permanent failure after retries."""
