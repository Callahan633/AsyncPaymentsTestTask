from functools import lru_cache

from src.application.use_cases.create_payment import CreatePaymentUseCase, GetPaymentUseCase
from src.infrastructure.db.engine import create_engine, create_session_factory
from src.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork


@lru_cache
def _session_factory():
    return create_session_factory(create_engine())


def _uow_factory() -> SqlAlchemyUnitOfWork:
    return SqlAlchemyUnitOfWork(_session_factory())


def get_create_payment_use_case() -> CreatePaymentUseCase:
    return CreatePaymentUseCase(_uow_factory)


def get_get_payment_use_case() -> GetPaymentUseCase:
    return GetPaymentUseCase(_uow_factory)
