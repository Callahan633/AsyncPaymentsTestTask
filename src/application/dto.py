from dataclasses import dataclass
from decimal import Decimal
from typing import Any


@dataclass
class CreatePaymentCommand:
    amount: Decimal
    currency: str
    description: str
    metadata: dict[str, Any]
    webhook_url: str
    idempotency_key: str
