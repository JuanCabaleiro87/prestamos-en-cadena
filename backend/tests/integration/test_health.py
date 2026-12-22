"""GET /api/health: estado del servicio y de la conexión con la base."""

from collections.abc import AsyncIterator

from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.http.dependencies import get_session
from prestamos.adapters.persistence.database import create_engine, create_session_factory

# Una base que no existe: el puerto 1 rechaza la conexión enseguida.
# La contraseña sirve para verificar que la respuesta no filtra la cadena de conexión.
UNREACHABLE_DATABASE_URL = "postgresql+asyncpg://prestamos:secreto-no-filtrar@127.0.0.1:1/nada"


async def test_health_reports_ok_when_database_is_reachable(client: AsyncClient) -> None:
    response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


async def test_health_reports_error_without_details_when_database_is_down(
    app: FastAPI, client: AsyncClient
) -> None:
    engine = create_engine(UNREACHABLE_DATABASE_URL)
    session_factory = create_session_factory(engine)

    async def unreachable_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = unreachable_session
    try:
        response = await client.get("/api/health")
    finally:
        await engine.dispose()

    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "error"}
    assert "secreto-no-filtrar" not in response.text
    assert "127.0.0.1" not in response.text
