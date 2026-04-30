from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from koe.config import get_settings


def _make_engine():
    return create_async_engine(get_settings().database_url, echo=False)


def _make_factory():
    return async_sessionmaker(_make_engine(), expire_on_commit=False)


AsyncSessionLocal = _make_factory()


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
