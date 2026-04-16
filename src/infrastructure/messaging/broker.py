from faststream.rabbit import RabbitBroker

from src.infrastructure.config import get_settings
from src.infrastructure.messaging.topology import (
    PAYMENTS_DLQ,
    PAYMENTS_DLX,
    PAYMENTS_EXCHANGE,
    PAYMENTS_NEW_QUEUE,
    PAYMENTS_PROCESSED_QUEUE,
)


def create_broker() -> RabbitBroker:
    return RabbitBroker(get_settings().rabbitmq_url)


async def declare_topology(broker: RabbitBroker) -> None:
    ex_main = await broker.declare_exchange(PAYMENTS_EXCHANGE)
    ex_dlx = await broker.declare_exchange(PAYMENTS_DLX)
    q_new = await broker.declare_queue(PAYMENTS_NEW_QUEUE)
    q_processed = await broker.declare_queue(PAYMENTS_PROCESSED_QUEUE)
    q_dlq = await broker.declare_queue(PAYMENTS_DLQ)
    await q_new.bind(ex_main, routing_key="new")
    await q_processed.bind(ex_main, routing_key="processed")
    await q_dlq.bind(ex_dlx, routing_key="dead")
