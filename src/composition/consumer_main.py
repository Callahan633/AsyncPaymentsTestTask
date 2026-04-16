import asyncio
import logging
import signal

import httpx

from src.application.use_cases.process_payment import ProcessPaymentUseCase
from src.infrastructure.config import get_settings
from src.infrastructure.db.engine import create_engine, create_session_factory
from src.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
from src.infrastructure.gateway.emulated_gateway import EmulatedPaymentGateway
from src.infrastructure.messaging.broker import create_broker, declare_topology
from src.infrastructure.messaging.consumers import (
    register_payment_consumer,
    register_webhook_consumer,
)
from src.infrastructure.messaging.publisher import RabbitMQEventPublisher
from src.infrastructure.outbox.relay import OutboxRelay
from src.infrastructure.webhook.http_sender import HttpWebhookSender


async def main() -> None:
    logging.basicConfig(level=get_settings().log_level)
    engine = create_engine()
    session_factory = create_session_factory(engine)
    broker = create_broker()

    def uow_factory() -> SqlAlchemyUnitOfWork:
        return SqlAlchemyUnitOfWork(session_factory)

    gateway = EmulatedPaymentGateway()
    process_uc = ProcessPaymentUseCase(uow_factory, gateway)
    register_payment_consumer(broker, process_uc)

    http_client = httpx.AsyncClient()
    webhook_sender = HttpWebhookSender(http_client)
    register_webhook_consumer(broker, webhook_sender)

    await broker.start()
    await declare_topology(broker)

    publisher = RabbitMQEventPublisher(broker)
    relay = OutboxRelay(session_factory, publisher)

    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, lambda: (relay.stop(), stop_event.set()))

    relay_task = asyncio.create_task(relay.run())
    try:
        await stop_event.wait()
    finally:
        relay.stop()
        await relay_task
        await broker.close()
        await http_client.aclose()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
