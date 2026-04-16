import logging
from uuid import UUID

from faststream.exceptions import RejectMessage
from faststream.rabbit import RabbitBroker

from src.application.ports.webhook_sender import WebhookSender
from src.application.use_cases.process_payment import ProcessPaymentUseCase
from src.infrastructure.messaging.topology import (
    PAYMENTS_EXCHANGE,
    PAYMENTS_NEW_QUEUE,
    PAYMENTS_PROCESSED_QUEUE,
)

logger = logging.getLogger(__name__)


def register_payment_consumer(
    broker: RabbitBroker, use_case: ProcessPaymentUseCase
) -> None:
    @broker.subscriber(queue=PAYMENTS_NEW_QUEUE, exchange=PAYMENTS_EXCHANGE)
    async def handle_new_payment(msg: dict) -> None:
        payment_id = UUID(msg["payment_id"])
        logger.info("processing payment %s", payment_id)
        await use_case.execute(payment_id)


def register_webhook_consumer(broker: RabbitBroker, sender: WebhookSender) -> None:
    @broker.subscriber(queue=PAYMENTS_PROCESSED_QUEUE, exchange=PAYMENTS_EXCHANGE)
    async def handle_processed_payment(msg: dict) -> None:
        url = msg["webhook_url"]
        try:
            await sender.send(url, msg)
        except Exception as exc:
            logger.error("webhook to %s failed permanently: %s — routing to DLQ", url, exc)
            raise RejectMessage() from exc
        logger.info("webhook delivered to %s", url)
