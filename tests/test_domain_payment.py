from decimal import Decimal

import pytest

from src.domain.payment.entity import Payment
from src.domain.payment.events import PaymentCreated, PaymentProcessed
from src.domain.payment.exceptions import (
    InvalidAmount,
    InvalidCurrency,
    InvalidStatusTransition,
)
from src.domain.payment.value_objects import (
    Currency,
    IdempotencyKey,
    Money,
    PaymentStatus,
)


def _make_payment() -> Payment:
    return Payment.create(
        money=Money(Decimal("100.00"), Currency.USD),
        description="test",
        metadata={"k": "v"},
        idempotency_key=IdempotencyKey("key-1"),
        webhook_url="https://example.com/hook",
    )


def test_create_payment_emits_created_event():
    p = _make_payment()
    events = p.pull_events()
    assert p.status is PaymentStatus.PENDING
    assert len(events) == 1
    assert isinstance(events[0], PaymentCreated)
    assert p.pull_events() == []


def test_mark_succeeded_transitions_and_emits_event():
    p = _make_payment()
    p.pull_events()
    p.mark_succeeded()
    assert p.status is PaymentStatus.SUCCEEDED
    assert p.processed_at is not None
    (evt,) = p.pull_events()
    assert isinstance(evt, PaymentProcessed)
    assert evt.status is PaymentStatus.SUCCEEDED


def test_mark_failed_transitions():
    p = _make_payment()
    p.mark_failed()
    assert p.status is PaymentStatus.FAILED


def test_double_transition_rejected():
    p = _make_payment()
    p.mark_succeeded()
    with pytest.raises(InvalidStatusTransition):
        p.mark_failed()


def test_invalid_amount():
    with pytest.raises(InvalidAmount):
        Money(Decimal("0"), Currency.USD)


def test_negative_amount_rejected():
    with pytest.raises(InvalidAmount):
        Money(Decimal("-1"), Currency.USD)


def test_invalid_currency():
    with pytest.raises(InvalidCurrency):
        Currency.parse("JPY")


def test_currency_parse_case_insensitive():
    assert Currency.parse("usd") is Currency.USD


def test_idempotency_key_validation():
    with pytest.raises(ValueError):
        IdempotencyKey("")


def test_idempotency_key_too_long():
    with pytest.raises(ValueError):
        IdempotencyKey("x" * 256)


def test_pull_events_twice_returns_empty_second_time():
    p = _make_payment()
    assert len(p.pull_events()) == 1
    assert p.pull_events() == []


def test_processed_at_initially_none():
    assert _make_payment().processed_at is None
