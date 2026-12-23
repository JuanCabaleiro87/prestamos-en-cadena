"""Entorno de Alembic en modo async.

La URL de la base sale de `Settings` (variable `DATABASE_URL`), salvo que quien invoque
a Alembic fije `sqlalchemy.url` (por ejemplo, los tests con la base de tests).
Así no hay credenciales en `alembic.ini`.
"""

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from prestamos.adapters.persistence.database import Base
from prestamos.config import get_settings

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Metadata de los modelos, para que `alembic revision --autogenerate` detecte los cambios.
target_metadata = Base.metadata


def database_url() -> str:
    return config.get_main_option("sqlalchemy.url") or get_settings().database_url


def run_migrations_offline() -> None:
    """Genera el SQL de las migraciones sin conectarse a la base (`alembic upgrade --sql`)."""
    context.configure(
        url=database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Aplica las migraciones con una conexión async.

    Alembic es sincrónico por dentro, así que se ejecuta con `run_sync` sobre la conexión async.
    """
    engine = create_async_engine(database_url(), poolclass=pool.NullPool)
    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await engine.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
