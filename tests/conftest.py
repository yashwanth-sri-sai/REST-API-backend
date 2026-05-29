import asyncio
from typing import AsyncGenerator
import httpx
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

from app.db.database import Base, get_db_session
from app.main import app
from app.api.repository_routes import get_github_client
from tests.fixtures.github_responses import MockGitHubClient, MOCK_GITHUB_SUCCESS_PAYLOAD

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    """
    Creates an instance of the default event loop for the test session.
    """
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_engine():
    """
    Initializes an async SQLite test engine, creating all tables.
    Drops all tables when the test session finishes.
    """
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """
    Yields an isolated database session that automatically rolls back all
    inserted data after the test completes.
    """
    connection = await test_engine.connect()
    transaction = await connection.begin()
    session = AsyncSession(bind=connection, expire_on_commit=False)

    yield session

    await session.close()
    await transaction.rollback()
    await connection.close()


@pytest.fixture
def mock_github_client() -> MockGitHubClient:
    """
    Returns a mock GitHubClient instance preloaded with MOCK_GITHUB_SUCCESS_PAYLOAD.
    """
    return MockGitHubClient(mock_payload=MOCK_GITHUB_SUCCESS_PAYLOAD)


@pytest.fixture
async def async_client(db_session, mock_github_client) -> AsyncGenerator[httpx.AsyncClient, None]:
    """
    Creates an isolated HTTPX AsyncClient for FastAPI route verification,
    overriding DB and client dependencies.
    Uses ASGITransport for modern HTTPX compatibility.
    """
    # Apply dependency overrides
    app.dependency_overrides[get_db_session] = lambda: db_session
    app.dependency_overrides[get_github_client] = lambda: mock_github_client

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    # Clear overrides after the test is complete
    app.dependency_overrides.clear()
