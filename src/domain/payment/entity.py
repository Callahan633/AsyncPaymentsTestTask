from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from src.domain.shared.event import DomainEvent

from .events import PaymentCreated, PaymentProcessed
from .exceptions import InvalidStatusTransition
from .value_objects import IdempotencyKey, Money, PaymentStatus


@dataclass
class Payment:
    id: UUID
    money: Money
    description: str
    metadata: dict[str, Any]
    idempotency_key: IdempotencyKey
    webhook_url: str
    status: PaymentStatus = PaymentStatus.PENDING
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    processed_at: datetime | None = None
    _events: list[DomainEvent] = field(default_factory=list, repr=False)

    @classmethod
    def create(
        cls,
        *,
        money: Money,
        description: str,
        metadata: dict[str, Any],
        idempotency_key: IdempotencyKey,
        webhook_url: str,
    ) -> "Payment":
        payment = cls(
            id=uuid4(),
            money=money,
            description=description,
            metadata=metadata,
            idempotency_key=idempotency_key,
            webhook_url=webhook_url,
        )
        payment._events.append(
            PaymentCreated(payment_id=payment.id, webhook_url=webhook_url)
        )
        return payment

    def mark_succeeded(self) -> None:
        self._transition(PaymentStatus.SUCCEEDED)

    def mark_failed(self) -> None:
        self._transition(PaymentStatus.FAILED)

    def _transition(self, new_status: PaymentStatus) -> None:
        if self.status is not PaymentStatus.PENDING:
            raise InvalidStatusTransition(
                f"Cannot transition from {self.status} to {new_status}"
            )
        self.status = new_status
        self.processed_at = datetime.now(UTC)
        self._events.append(
            PaymentProcessed(
                payment_id=self.id,
                status=new_status,
                webhook_url=self.webhook_url,
            )
        )

    def pull_events(self) -> list[DomainEvent]:
        events, self._events = self._events, []
        return events
