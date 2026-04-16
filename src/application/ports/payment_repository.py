from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.payment.entity import Payment
from src.domain.payment.value_objects import IdempotencyKey


class PaymentRepository(ABC):
    @abstractmethod
    async def add(self, payment: Payment) -> None: ...

    @abstractmethod
    async def get(self, payment_id: UUID) -> Payment | None: ...

    @abstractmethod
    async def get_by_idempotency_key(self, key: IdempotencyKey) -> Payment | None: ...

    @abstractmethod
    async def update(self, payment: Payment) -> None: ...
