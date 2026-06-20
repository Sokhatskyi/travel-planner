import httpx
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from app import models  # noqa: F401  (registers ORM models on Base.metadata)
from app.api.deps import get_artwork_service
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from tests.fakes import FakeArtworkService


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def engine():
    # NullPool: no pooled connections survive across the per-test event loops.
    eng = create_async_engine(get_settings().TEST_DATABASE_URL, poolclass=NullPool)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def db_session(engine):
    # Bind a session to an outer transaction; the service's commit()s become
    # savepoints, and the outer rollback discards everything after each test.
    conn = await engine.connect()
    trans = await conn.begin()
    session = AsyncSession(
        bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False
    )
    try:
        yield session
    finally:
        await session.close()
        await trans.rollback()
        await conn.close()


@pytest.fixture
def fake_artwork():
    return FakeArtworkService()


@pytest_asyncio.fixture
async def client(db_session, fake_artwork):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_artwork_service] = lambda: fake_artwork
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http
    app.dependency_overrides.clear()
