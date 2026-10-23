from typing import AsyncGenerator, Callable, Optional

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from src.configurations.settings import settings
from src.metrics import DB_POOL_IDLE, DB_POOL_IN_USE

__all__ = ["global_init", "get_async_session", "dispose_engine"]

__async_engine: Optional[AsyncEngine] = None
__session_factory: Optional[Callable[[], AsyncSession]] = None


def global_init() -> None:
    global __async_engine, __session_factory

    if __session_factory:
        return

    if not __async_engine:
        # pool_pre_ping проверяет соединение перед выдачей из пула, чтобы пережить перезапуск базы
        __async_engine = create_async_engine(url=settings.database_url, pool_size=settings.db_pool_size, pool_pre_ping=True)

        # Значения пула считываются, когда Victoria Metrics запрашивает метрики
        DB_POOL_IN_USE.set_function(__async_engine.pool.checkedout)
        DB_POOL_IDLE.set_function(__async_engine.pool.checkedin)

    # expire_on_commit=False: после commit атрибуты объектов остаются загруженными и не вызывают скрытых запросов
    __session_factory = async_sessionmaker(__async_engine, expire_on_commit=False)


async def dispose_engine() -> None:
    # Закрывает все соединения пула при остановке приложения
    global __async_engine, __session_factory

    if __async_engine is not None:
        await __async_engine.dispose()

    __async_engine = None
    __session_factory = None


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    if not __session_factory:
        raise RuntimeError("You must call global_init() before using this method")

    async with __session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
