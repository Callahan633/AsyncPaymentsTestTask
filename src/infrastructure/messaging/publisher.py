import json
from typing import Any

from faststream.rabbit import RabbitBroker

from src.infrastructure.messaging.topology import (
    NEW_ROUTING_KEY,
    PAYMENTS_EXCHANGE,
    PROCESSED_ROUTING_KEY,
)


class RabbitMQEventPublisher:
    def __init__(self, broker: RabbitBroker) -> None:
        self._broker = broker

    async def publish_new_payment(self, payload: dict[str, Any]) -> None:
        await self._publish(payload, NEW_ROUTING_KEY)

    async def publish_processed_payment(self, payload: dict[str, Any]) -> None:
        await self._publish(payload, PROCESSED_ROUTING_KEY)

    async def _publish(self, payload: dict[str, Any], routing_key: str) -> None:
        await self._broker.publish(
            message=json.dumps(payload).encode(),
            exchange=PAYMENTS_EXCHANGE,
            routing_key=routing_key,
            content_type="application/json",
            persist=True,
        )
