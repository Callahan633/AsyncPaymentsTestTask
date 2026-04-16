from abc import ABC, abstractmethod
from types import TracebackType

from .outbox_repository import OutboxRepository
from .payment_repository import PaymentRepository


class UnitOfWork(ABC):
    payments: PaymentRepository
    outbox: OutboxRepository

    @abstractmethod
    async def __aenter__(self) -> "UnitOfWork": ...

    @abstractmethod
    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...

    @abstractmethod
    async def commit(self) -> None: ...

    @abstractmethod
    async def rollback(self) -> None: ...
