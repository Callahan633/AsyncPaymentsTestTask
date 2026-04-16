import asyncio
import random
from uuid import UUID

from src.application.ports.payment_gateway import PaymentGateway


class EmulatedPaymentGateway(PaymentGateway):
    def __init__(
        self,
        success_rate: float = 0.9,
        min_delay_s: float = 2.0,
        max_delay_s: float = 5.0,
    ) -> None:
        self._success_rate = success_rate
        self._min = min_delay_s
        self._max = max_delay_s

    async def charge(self, payment_id: UUID) -> bool:
        await asyncio.sleep(random.uniform(self._min, self._max))
        return random.random() < self._success_rate
