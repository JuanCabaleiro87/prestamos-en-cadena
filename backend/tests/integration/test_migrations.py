"""Las migraciones de Alembic están al día con los modelos."""

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Connection
from sqlalchemy.ext.asyncio import AsyncEngine

from prestamos.adapters.persistence.models import Base


def pending_changes(connection: Connection) -> list[object]:
    context = MigrationContext.configure(connection)
    return list(compare_metadata(context, Base.metadata))


async def test_models_match_the_migrated_database(engine: AsyncEngine) -> None:
    """Si falla, falta una migración: `uv run alembic revision --autogenerate -m "..."`."""
    async with engine.connect() as connection:
        changes = await connection.run_sync(pending_changes)

    assert changes == []
