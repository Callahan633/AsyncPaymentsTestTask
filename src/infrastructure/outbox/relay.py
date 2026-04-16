import asyncio
import logging

from src.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
from src.infrastructure.messaging.publisher import RabbitMQEventPublisher

logger = logging.getLogger(__name__)


class OutboxRelay:
    def __init__(
        self,
        session_factory,
        publisher: RabbitMQEventPublisher,
        poll_interval: float = 1.0,
        batch_size: int = 50,
    ) -> None:
        self._session_factory = session_factory
        self._publisher = publisher
        self._poll_interval = poll_interval
        self._batch_size = batch_size
        self._stop = asyncio.Event()

    async def run(self) -> None:
        logger.info("outbox relay started")
        while not self._stop.is_set():
            try:
                sent = await self._tick()
            except Exception:
                logger.exception("outbox relay tick failed")
                sent = 0
            if sent == 0:
                try:
                    await asyncio.wait_for(self._stop.wait(), timeout=self._poll_interval)
                except asyncio.TimeoutError:
                    pass
        logger.info("outbox relay stopped")

    def stop(self) -> None:
        self._stop.set()

    async def _tick(self) -> int:
        async with SqlAlchemyUnitOfWork(self._session_factory) as uow:
            messages = await uow.outbox.fetch_unsent(self._batch_size)
            if not messages:
                return 0
            for msg in messages:
                if msg.event_type == "payments.new":
                    await self._publisher.publish_new_payment(msg.payload)
                elif msg.event_type == "payments.processed":
                    await self._publisher.publish_processed_payment(msg.payload)
                else:
                    logger.warning("unknown outbox event_type=%s; skipping", msg.event_type)
                    continue
                await uow.outbox.mark_sent(msg.id)
            await uow.commit()
            return len(messages)
