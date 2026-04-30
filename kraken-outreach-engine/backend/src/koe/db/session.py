from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from koe.config import get_settings

_engine = None
_factory = None


def _get_engine():
    global _engine
    if _engine is None:
        _engine = create_async_engine(get_settings().database_url, echo=False)
    return _engine


def _get_factory():
    global _factory
    if _factory is None:
        _factory = async_sessionmaker(_get_engine(), expire_on_commit=False)
    return _factory


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with _get_factory()() as session:
        yield session


def get_engine():
    return _get_engine()


@asynccontextmanager
async def AsyncSessionLocal():
    async with _get_factory()() as session:
        yield session
