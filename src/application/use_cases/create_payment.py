from datetime import UTC, datetime
from uuid import UUID, uuid4

from src.application.dto import CreatePaymentCommand
from src.application.ports.outbox_repository import OutboxMessage
from src.application.ports.unit_of_work import UnitOfWork
from src.domain.payment.entity import Payment
from src.domain.payment.events import PaymentCreated
from src.domain.payment.value_objects import Currency, IdempotencyKey, Money


class CreatePaymentUseCase:
    def __init__(self, uow_factory):
        self._uow_factory = uow_factory

    async def execute(self, cmd: CreatePaymentCommand) -> Payment:
        key = IdempotencyKey(cmd.idempotency_key)
        async with self._uow_factory() as uow:
            existing = await uow.payments.get_by_idempotency_key(key)
            if existing is not None:
                return existing

            payment = Payment.create(
                money=Money(cmd.amount, Currency.parse(cmd.currency)),
                description=cmd.description,
                metadata=cmd.metadata,
                idempotency_key=key,
                webhook_url=cmd.webhook_url,
            )
            await uow.payments.add(payment)

            for evt in payment.pull_events():
                if isinstance(evt, PaymentCreated):
                    await uow.outbox.add(
                        OutboxMessage(
                            id=uuid4(),
                            event_type="payments.new",
                            payload={
                                "payment_id": str(evt.payment_id),
                                "webhook_url": evt.webhook_url,
                            },
                            created_at=datetime.now(UTC),
                        )
                    )

            await uow.commit()
            return payment


class GetPaymentUseCase:
    def __init__(self, uow_factory):
        self._uow_factory = uow_factory

    async def execute(self, payment_id: UUID) -> Payment | None:
        async with self._uow_factory() as uow:
            return await uow.payments.get(payment_id)
