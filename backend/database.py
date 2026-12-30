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
    names = {row[1] for row in columns}
    if "stock_unit" not in names:
        await conn.exec_driver_sql("ALTER TABLE bottles ADD COLUMN stock_unit VARCHAR(12) NOT NULL DEFAULT 'ml'")
    if "quantity" not in names:
        await conn.exec_driver_sql("ALTER TABLE bottles ADD COLUMN quantity FLOAT")
    if "remaining_ml" not in names:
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
