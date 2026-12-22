"""Conexión a PostgreSQL con SQLAlchemy async (driver asyncpg)."""

from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

# Nombres explícitos para índices y restricciones, así las migraciones de Alembic
# generan siempre los mismos nombres y se pueden revertir.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base de los modelos de SQLAlchemy. Alembic compara su metadata con la base."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def create_engine(database_url: str) -> AsyncEngine:
    """Crea el pool de conexiones. Se crea una vez al arrancar la app y se cierra al apagarla."""
    return create_async_engine(database_url, pool_pre_ping=True)


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Fábrica de sesiones: cada request abre la suya.

    `expire_on_commit=False` evita que los objetos se invaliden después del commit,
    porque en modo async no se pueden recargar de forma implícita.
    """
    return async_sessionmaker(engine, expire_on_commit=False)
