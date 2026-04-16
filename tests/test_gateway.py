from uuid import uuid4

from src.infrastructure.gateway.emulated_gateway import EmulatedPaymentGateway


async def test_gateway_always_succeeds_when_rate_1():
    gw = EmulatedPaymentGateway(success_rate=1.0, min_delay_s=0, max_delay_s=0)
    assert all([await gw.charge(uuid4()) for _ in range(20)])


async def test_gateway_always_fails_when_rate_0():
    gw = EmulatedPaymentGateway(success_rate=0.0, min_delay_s=0, max_delay_s=0)
    assert not any([await gw.charge(uuid4()) for _ in range(20)])
