from src.domain.payment.entity import Payment
from src.domain.payment.value_objects import Currency, IdempotencyKey, Money, PaymentStatus

from .models import PaymentModel


def payment_to_model(p: Payment) -> PaymentModel:
    return PaymentModel(
        id=p.id,
        amount=p.money.amount,
        currency=p.money.currency.value,
        description=p.description,
        payment_metadata=p.metadata,
        status=p.status.value,
        idempotency_key=p.idempotency_key.value,
        webhook_url=p.webhook_url,
        created_at=p.created_at,
        processed_at=p.processed_at,
    )


def apply_to_model(p: Payment, m: PaymentModel) -> None:
    m.status = p.status.value
    m.processed_at = p.processed_at


def model_to_payment(m: PaymentModel) -> Payment:
    return Payment(
        id=m.id,
        money=Money(m.amount, Currency(m.currency)),
        description=m.description,
        metadata=dict(m.payment_metadata),
        idempotency_key=IdempotencyKey(m.idempotency_key),
        webhook_url=m.webhook_url,
        status=PaymentStatus(m.status),
        created_at=m.created_at,
        processed_at=m.processed_at,
    )
