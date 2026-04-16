from decimal import Decimal

from src.domain.payment.entity import Payment
from src.domain.payment.value_objects import Currency, IdempotencyKey, Money


async def test_payment_round_trip(uow_factory):
    payment = Payment.create(
        money=Money(Decimal("42.50"), Currency.EUR),
        description="round trip",
        metadata={"foo": "bar"},
        idempotency_key=IdempotencyKey("rt-key-1"),
        webhook_url="https://example.com/rt",
    )

    async with uow_factory() as uow:
        await uow.payments.add(payment)
        await uow.commit()

    async with uow_factory() as uow:
        loaded = await uow.payments.get(payment.id)
        assert loaded is not None
        assert loaded.money.amount == Decimal("42.5000")
        assert loaded.money.currency is Currency.EUR
        assert loaded.idempotency_key.value == "rt-key-1"
        assert loaded.metadata == {"foo": "bar"}

        by_key = await uow.payments.get_by_idempotency_key(IdempotencyKey("rt-key-1"))
        assert by_key is not None
        assert by_key.id == payment.id
