from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from .exceptions import InvalidAmount, InvalidCurrency


class Currency(StrEnum):
    RUB = "RUB"
    USD = "USD"
    EUR = "EUR"

    @classmethod
    def parse(cls, value: str) -> "Currency":
        try:
            return cls(value.upper())
        except ValueError as exc:
            raise InvalidCurrency(f"Unsupported currency: {value}") from exc


class PaymentStatus(StrEnum):
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: Currency

    def __post_init__(self) -> None:
        if self.amount <= 0:
            raise InvalidAmount("Amount must be positive")


@dataclass(frozen=True)
class IdempotencyKey:
    value: str

    def __post_init__(self) -> None:
        if not self.value or len(self.value) > 255:
            raise ValueError("Idempotency key must be 1..255 chars")
