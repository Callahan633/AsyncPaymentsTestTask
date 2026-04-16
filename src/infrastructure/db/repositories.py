from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.ports.outbox_repository import OutboxMessage, OutboxRepository
from src.application.ports.payment_repository import PaymentRepository
from src.domain.payment.entity import Payment
from src.domain.payment.value_objects import IdempotencyKey

from .mappers import apply_to_model, model_to_payment, payment_to_model
from .models import OutboxModel, PaymentModel


class SqlPaymentRepository(PaymentRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, payment: Payment) -> None:
        self._session.add(payment_to_model(payment))

    async def get(self, payment_id: UUID) -> Payment | None:
        m = await self._session.get(PaymentModel, payment_id)
        return model_to_payment(m) if m else None

    async def get_by_idempotency_key(self, key: IdempotencyKey) -> Payment | None:
        stmt = select(PaymentModel).where(PaymentModel.idempotency_key == key.value)
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return model_to_payment(m) if m else None

    async def update(self, payment: Payment) -> None:
        m = await self._session.get(PaymentModel, payment.id)
        if m is None:
            raise ValueError(f"Payment {payment.id} not found")
        apply_to_model(payment, m)


class SqlOutboxRepository(OutboxRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, message: OutboxMessage) -> None:
        self._session.add(
            OutboxModel(
                id=message.id,
                event_type=message.event_type,
                payload=message.payload,
                created_at=message.created_at,
                sent_at=message.sent_at,
            )
        )

    async def fetch_unsent(self, limit: int = 100) -> list[OutboxMessage]:
        stmt = (
            select(OutboxModel)
            .where(OutboxModel.sent_at.is_(None))
            .order_by(OutboxModel.created_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [
            OutboxMessage(
                id=r.id,
                event_type=r.event_type,
                payload=dict(r.payload),
                created_at=r.created_at,
                sent_at=r.sent_at,
            )
            for r in rows
        ]

    async def mark_sent(self, message_id: UUID) -> None:
        from datetime import UTC

        await self._session.execute(
            update(OutboxModel)
            .where(OutboxModel.id == message_id)
            .values(sent_at=datetime.now(UTC))
        )
