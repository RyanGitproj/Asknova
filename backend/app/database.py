from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base

from app.config import settings

# Lazy initialization — the engine and session factory are created on first
# access rather than at module-import time.  This allows test suites to set
# DATABASE_URL *before* the engine is created.

_engine = None
_session_factory = None

Base = declarative_base()


def _build_engine_and_session() -> None:
    """Create the async engine and session factory (idempotent)."""
    global _engine, _session_factory
    if _engine is not None:
        return

    _database_url = settings.DATABASE_URL
    if _database_url.startswith("postgresql://"):
        _database_url = _database_url.replace("postgresql://", "postgresql+asyncpg://", 1)

    _is_sqlite = _database_url.startswith("sqlite")

    _engine_kwargs: dict = {"echo": False}
    if not _is_sqlite:
        _engine_kwargs.update(
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,
            pool_recycle=3600,
        )

    _engine = create_async_engine(_database_url, **_engine_kwargs)
    _session_factory = async_sessionmaker(
        bind=_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


@property
def _lazy_engine(self):
    _build_engine_and_session()
    return _engine


@property
def _lazy_session_factory(self):
    _build_engine_and_session()
    return _session_factory


class _EngineProxy:
    """Proxy that forwards attribute access to the real engine once created."""

    def __getattr__(self, name):
        _build_engine_and_session()
        return getattr(_engine, name)


class _SessionFactoryProxy:
    """Proxy that forwards calls to the real session factory once created."""

    def __call__(self, **kwargs):
        _build_engine_and_session()
        return _session_factory(**kwargs)

    def __getattr__(self, name):
        _build_engine_and_session()
        return getattr(_session_factory, name)


engine = _EngineProxy()
AsyncSessionLocal = _SessionFactoryProxy()


async def get_db() -> AsyncSession:
    """FastAPI dependency that yields an async database session."""
    _build_engine_and_session()
    async with _session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
