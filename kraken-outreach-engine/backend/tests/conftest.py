import pytest_asyncio
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from koe.db.models import Base

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

# SQLite does not support the PostgreSQL JSONB type.
# Patch it to render as plain JSON for the test engine.
JSONB.__class_getitem__ = classmethod(lambda cls, item: sa.JSON())  # type: ignore[attr-defined]


def _patch_jsonb_for_sqlite(target, connection, **kw):
    """Swap JSONB columns to JSON before DDL runs on SQLite."""


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine(TEST_DB_URL, echo=False)

    def _render_as_json(conn, cursor, statement, parameters, context, executemany):
        pass

    # Override JSONB → JSON at the column level before create_all
    original_type_map = {}
    for table in Base.metadata.tables.values():
        for col in table.columns:
            if isinstance(col.type, JSONB):
                original_type_map[(table.name, col.name)] = col.type
                col.type = sa.JSON()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Restore original types so the production ORM remains unaffected
    for table in Base.metadata.tables.values():
        for col in table.columns:
            if (table.name, col.name) in original_type_map:
                col.type = original_type_map[(table.name, col.name)]

    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()
