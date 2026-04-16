from decimal import Decimal

from src.application.dto import CreatePaymentCommand
from src.application.use_cases.create_payment import CreatePaymentUseCase
from src.infrastructure.outbox.relay import OutboxRelay


class _FakePublisher:
    def __init__(self):
        self.new = []
        self.processed = []

    async def publish_new_payment(self, payload):
        self.new.append(payload)

    async def publish_processed_payment(self, payload):
        self.processed.append(payload)


async def test_relay_publishes_and_marks_sent(uow_factory, session_factory):
    create = CreatePaymentUseCase(uow_factory)
    await create.execute(
        CreatePaymentCommand(
            amount=Decimal("1"),
            currency="USD",
            description="",
            metadata={},
            webhook_url="https://x",
            idempotency_key="relay-1",
        )
    )

    pub = _FakePublisher()
    relay = OutboxRelay(session_factory, pub, poll_interval=0.01)
    sent = await relay._tick()

    assert sent == 1
    assert len(pub.new) == 1

    async with uow_factory() as uow:
        assert await uow.outbox.fetch_unsent() == []


async def test_relay_tick_empty_returns_zero(session_factory):
    pub = _FakePublisher()
    relay = OutboxRelay(session_factory, pub)
    assert await relay._tick() == 0
