"""Async SQLAlchemy database setup."""
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from backend.config import DATA_DIR

DATABASE_URL = f"sqlite+aiosqlite:///{DATA_DIR / 'home_bar.db'}"

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""

    pass


async def _run_migrations(conn) -> None:
    """Apply incremental schema migrations for existing databases."""
    columns = await conn.exec_driver_sql("PRAGMA table_info(bottles)")
    if "remaining_ml" not in {row[1] for row in columns}:
        await conn.exec_driver_sql("ALTER TABLE bottles ADD COLUMN remaining_ml FLOAT")


async def init_db() -> None:
    """Create all database tables and apply pending migrations."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await _run_migrations(conn)


async def get_session() -> AsyncSession:
    """Yield an async database session."""
    async with async_session() as session:
        yield session
