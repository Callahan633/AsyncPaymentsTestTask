from decimal import Decimal
from uuid import UUID, uuid4

from src.application.dto import CreatePaymentCommand
from src.application.ports.payment_gateway import PaymentGateway
from src.application.use_cases.create_payment import CreatePaymentUseCase, GetPaymentUseCase
from src.application.use_cases.process_payment import ProcessPaymentUseCase
from src.domain.payment.value_objects import PaymentStatus


class _FakeGateway(PaymentGateway):
    def __init__(self, success: bool) -> None:
        self.success = success
        self.calls = 0

    async def charge(self, payment_id: UUID) -> bool:
        self.calls += 1
        return self.success


def _cmd(key="k-1"):
    return CreatePaymentCommand(
        amount=Decimal("7.50"),
        currency="USD",
        description="uc",
        metadata={"m": 1},
        webhook_url="https://example.com/h",
        idempotency_key=key,
    )


async def test_create_payment_persists_and_writes_outbox(uow_factory):
    uc = CreatePaymentUseCase(uow_factory)
    p = await uc.execute(_cmd("uc-1"))

    async with uow_factory() as uow:
        loaded = await uow.payments.get(p.id)
        assert loaded is not None
        assert loaded.status is PaymentStatus.PENDING
        msgs = await uow.outbox.fetch_unsent()
        assert len(msgs) == 1
        assert msgs[0].event_type == "payments.new"
        assert msgs[0].payload["payment_id"] == str(p.id)


async def test_create_payment_is_idempotent(uow_factory):
    uc = CreatePaymentUseCase(uow_factory)
    p1 = await uc.execute(_cmd("uc-idem"))
    p2 = await uc.execute(_cmd("uc-idem"))
    assert p1.id == p2.id

    async with uow_factory() as uow:
        msgs = await uow.outbox.fetch_unsent()
        assert len(msgs) == 1  # no duplicate outbox row


async def test_get_payment_returns_none_for_unknown(uow_factory):
    uc = GetPaymentUseCase(uow_factory)
    assert await uc.execute(uuid4()) is None


async def test_process_payment_success(uow_factory):
    create = CreatePaymentUseCase(uow_factory)
    p = await create.execute(_cmd("proc-ok"))

    gateway = _FakeGateway(success=True)
    process = ProcessPaymentUseCase(uow_factory, gateway)
    await process.execute(p.id)

    async with uow_factory() as uow:
        loaded = await uow.payments.get(p.id)
        assert loaded is not None
        assert loaded.status is PaymentStatus.SUCCEEDED
        assert loaded.processed_at is not None
        msgs = await uow.outbox.fetch_unsent()
        assert any(m.event_type == "payments.processed" for m in msgs)


async def test_process_payment_failure(uow_factory):
    create = CreatePaymentUseCase(uow_factory)
    p = await create.execute(_cmd("proc-fail"))

    gateway = _FakeGateway(success=False)
    process = ProcessPaymentUseCase(uow_factory, gateway)
    await process.execute(p.id)

    async with uow_factory() as uow:
        loaded = await uow.payments.get(p.id)
        assert loaded.status is PaymentStatus.FAILED


async def test_process_payment_already_processed_is_noop(uow_factory):
    create = CreatePaymentUseCase(uow_factory)
    p = await create.execute(_cmd("proc-noop"))

    gateway = _FakeGateway(success=True)
    process = ProcessPaymentUseCase(uow_factory, gateway)
    await process.execute(p.id)
    await process.execute(p.id)  # second run should not change state

    assert gateway.calls == 1  # second run short-circuited before gateway


async def test_process_payment_unknown_id_is_noop(uow_factory):
    gateway = _FakeGateway(success=True)
    process = ProcessPaymentUseCase(uow_factory, gateway)
    await process.execute(uuid4())
    assert gateway.calls == 0
