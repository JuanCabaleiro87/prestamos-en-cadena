"""La migración carga el listado fijo de categorías (S-03), y los tests no lo borran."""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

EXPECTED = [
    "Libros",
    "Juegos de mesa",
    "Videojuegos",
    "Películas y series",
    "Música",
    "Herramientas",
    "Electrónica",
    "Cocina",
    "Deportes",
    "Camping y viajes",
    "Ropa y disfraces",
    "Otra",
]


async def category_names(engine: AsyncEngine) -> list[str]:
    async with engine.connect() as connection:
        result = await connection.execute(text("SELECT name FROM categories ORDER BY position"))
        return list(result.scalars())


async def test_migration_loads_the_categories_in_order(engine: AsyncEngine) -> None:
    assert await category_names(engine) == EXPECTED


async def test_categories_survive_the_cleanup_after_each_test(engine: AsyncEngine) -> None:
    """Corre después del anterior, y por lo tanto después de vaciar las tablas."""
    assert await category_names(engine) == EXPECTED
