import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from src.infrastructure.config import get_settings
from src.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
from src.presentation.api import deps as api_deps


@pytest.fixture(autouse=True)
async def session_factory():
    engine = create_async_engine(get_settings().database_url, poolclass=NullPool)
    sf = async_sessionmaker(engine, expire_on_commit=False)
    async with sf() as s:
        await s.execute(text("TRUNCATE payments, outbox"))
        await s.commit()
    api_deps._session_factory = lambda: sf
    yield sf
    await engine.dispose()


@pytest.fixture
def uow_factory(session_factory):
    return lambda: SqlAlchemyUnitOfWork(session_factory)
