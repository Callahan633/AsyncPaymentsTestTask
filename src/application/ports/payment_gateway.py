from abc import ABC, abstractmethod
from uuid import UUID


class PaymentGateway(ABC):
    @abstractmethod
    async def charge(self, payment_id: UUID) -> bool:
        """Process the payment. Returns True on success, False on failure."""
