from dataclasses import dataclass
from uuid import UUID

from src.domain.shared.event import DomainEvent

from .value_objects import PaymentStatus


@dataclass(frozen=True, kw_only=True)
class PaymentCreated(DomainEvent):
    payment_id: UUID
    webhook_url: str


@dataclass(frozen=True, kw_only=True)
class PaymentProcessed(DomainEvent):
    payment_id: UUID
    status: PaymentStatus
    webhook_url: str
