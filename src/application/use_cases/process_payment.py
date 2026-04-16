import logging
from datetime import UTC, datetime
from uuid import UUID, uuid4

from src.application.ports.outbox_repository import OutboxMessage
from src.application.ports.payment_gateway import PaymentGateway
from src.domain.payment.events import PaymentProcessed
from src.domain.payment.value_objects import PaymentStatus

logger = logging.getLogger(__name__)


class ProcessPaymentUseCase:
    def __init__(self, uow_factory, gateway: PaymentGateway) -> None:
        self._uow_factory = uow_factory
        self._gateway = gateway

    async def execute(self, payment_id: UUID) -> None:
        async with self._uow_factory() as uow:
            payment = await uow.payments.get(payment_id)
            if payment is None:
                logger.warning("payment %s not found, skipping", payment_id)
                return
            if payment.status is not PaymentStatus.PENDING:
                logger.info("payment %s already processed (%s), skipping", payment_id, payment.status)
                return

        success = await self._gateway.charge(payment_id)

        async with self._uow_factory() as uow:
            payment = await uow.payments.get(payment_id)
            if payment is None or payment.status is not PaymentStatus.PENDING:
                return
            if success:
                payment.mark_succeeded()
            else:
                payment.mark_failed()
            await uow.payments.update(payment)

            for evt in payment.pull_events():
                if isinstance(evt, PaymentProcessed):
                    await uow.outbox.add(
                        OutboxMessage(
                            id=uuid4(),
                            event_type="payments.processed",
                            payload={
                                "payment_id": str(evt.payment_id),
                                "status": evt.status.value,
                                "webhook_url": evt.webhook_url,
                            },
                            created_at=datetime.now(UTC),
                        )
                    )
            await uow.commit()
