from collections.abc import AsyncGenerator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


class Base(DeclarativeBase):
    pass


def _build_engine():
    url = settings.DATABASE_URL
    kwargs: dict = {"echo": False, "future": True}
    if url.startswith("postgresql"):
        kwargs["pool_pre_ping"] = True
        kwargs["pool_size"] = 10
        kwargs["max_overflow"] = 20
    return create_async_engine(url, **kwargs)


engine = _build_engine()
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def set_rls_branch_context(session: AsyncSession, branch_id: str | None) -> None:
    """Set PostgreSQL session variable for single-brand branch_id RLS policies."""
    if not settings.DATABASE_URL.startswith("postgresql"):
        return
    val = str(branch_id) if branch_id else "ALL"
    await session.execute(text("SELECT set_config('app.branch_id', :val, true)"), {"val": val})


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
