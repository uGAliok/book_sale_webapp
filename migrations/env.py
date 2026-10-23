import asyncio

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from src.configurations.logging_config import setup_logging
from src.configurations.settings import settings
from src.models import books, sellers  # noqa: F401 импорт регистрирует таблицы в BaseModel.metadata
from src.models.base import BaseModel

config = context.config

# Логи миграций в том же JSON-формате, что и у бэкенда
setup_logging(settings.log_level, "bookstore-migrate", settings.app_version, settings.deployment_environment)

# Описание таблиц из моделей: по нему autogenerate сравнивает модели с базой
target_metadata = BaseModel.metadata


def run_migrations_offline() -> None:
    # Режим --sql: не подключаемся к базе, а печатаем SQL-скрипт
    context.configure(url=settings.database_url, target_metadata=target_metadata, literal_binds=True, dialect_opts={"paramstyle": "named"})

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    # NullPool: процесс разовый, пул соединений ему не нужен
    engine = create_async_engine(settings.database_url, poolclass=pool.NullPool)

    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await engine.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
