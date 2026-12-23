"""Una transacción por request: se confirma si el endpoint termina bien y se revierte si falla."""

from collections.abc import AsyncIterator
from typing import Annotated

import pytest
from fastapi import APIRouter, Depends, FastAPI, HTTPException, status
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from prestamos.adapters.http.dependencies import get_session

probe_router = APIRouter()


@probe_router.post("/probe/{value}", status_code=status.HTTP_204_NO_CONTENT)
async def write_probe(
    value: str,
    session: Annotated[AsyncSession, Depends(get_session)],
    fail: bool = False,
) -> None:
    """Escribe una fila y, si se le pide, falla después de escribirla."""
    await session.execute(
        text("INSERT INTO transaction_probe (value) VALUES (:value)"), {"value": value}
    )
    if fail:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT)


@pytest.fixture
async def probe_table(engine: AsyncEngine) -> AsyncIterator[None]:
    async with engine.begin() as connection:
        await connection.execute(text("CREATE TABLE transaction_probe (value text)"))
    yield
    async with engine.begin() as connection:
        await connection.execute(text("DROP TABLE transaction_probe"))


@pytest.fixture
def app_with_probe(app: FastAPI) -> FastAPI:
    app.include_router(probe_router, prefix="/api")
    return app


async def stored_values(engine: AsyncEngine) -> list[str]:
    async with engine.connect() as connection:
        result = await connection.execute(text("SELECT value FROM transaction_probe"))
        return list(result.scalars())


@pytest.mark.usefixtures("probe_table", "app_with_probe")
async def test_successful_request_commits(client: AsyncClient, engine: AsyncEngine) -> None:
    response = await client.post("/api/probe/guardado")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert await stored_values(engine) == ["guardado"]


@pytest.mark.usefixtures("probe_table", "app_with_probe")
async def test_failed_request_rolls_back(client: AsyncClient, engine: AsyncEngine) -> None:
    response = await client.post("/api/probe/descartado", params={"fail": True})

    assert response.status_code == status.HTTP_409_CONFLICT
    assert await stored_values(engine) == []
