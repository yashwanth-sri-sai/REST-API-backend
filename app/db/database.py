from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

# Create the async engine with tuned connection pool sizes.
# pool_size: sets the base pool connection limit.
# max_overflow: allows auxiliary connections during spike transactions.
# pool_pre_ping=True recycles dead database connection sockets.
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    echo=settings.ENVIRONMENT == "development",
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_timeout=settings.DB_POOL_TIMEOUT,
)

# Configure the sessionmaker for async sessions.
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """
    Base class for all SQLAlchemy ORM models.
    """
    pass


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency provider that yields an AsyncSession.
    The session is automatically and safely closed when the context block exits.
    """
    async with AsyncSessionLocal() as session:
        yield session


async def init_db() -> None:
    """
    Asynchronously creates all tables registered on the Base metadata.
    Imports models locally to prevent circular dependencies.
    """
    from app.models.repository import Repository  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
