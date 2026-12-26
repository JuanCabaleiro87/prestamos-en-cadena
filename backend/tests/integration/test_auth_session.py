"""Sesión en cookie y usuario actual."""

import pytest
from fastapi import FastAPI, status
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from prestamos.adapters.http.dependencies import get_clock
from prestamos.domain.sessions import SESSION_DURATION
from tests.fakes import NOW, FixedClock
from tests.integration.auth_helpers import SESSION_COOKIE, register

LOGIN_REQUIRED = {"detail": "Iniciá sesión para seguir."}


@pytest.fixture
def clock(app: FastAPI) -> FixedClock:
    """Reloj fijo para toda la app: el test lo avanza para vencer la sesión."""
    clock = FixedClock(NOW)
    app.dependency_overrides[get_clock] = lambda: clock
    return clock


async def me(client: AsyncClient) -> tuple[int, object]:
    response = await client.get("/api/auth/me")
    return response.status_code, response.json()


async def test_current_user_with_a_session(client: AsyncClient) -> None:
    registered = (await register(client, "juan_99")).json()

    assert await me(client) == (status.HTTP_200_OK, registered)


async def test_current_user_has_no_role(client: AsyncClient) -> None:
    await register(client, "juan_99")

    response = await client.get("/api/auth/me")

    assert set(response.json()) == {"id", "username"}


async def test_without_a_session(client: AsyncClient) -> None:
    assert await me(client) == (status.HTTP_401_UNAUTHORIZED, LOGIN_REQUIRED)


async def test_with_a_tampered_cookie(client: AsyncClient) -> None:
    response = await register(client, "juan_99")
    client.cookies.set(SESSION_COOKIE, response.cookies[SESSION_COOKIE] + "x")

    assert await me(client) == (status.HTTP_401_UNAUTHORIZED, LOGIN_REQUIRED)


async def test_session_expires_after_seven_days(client: AsyncClient, clock: FixedClock) -> None:
    await register(client, "juan_99")

    clock.advance(SESSION_DURATION)

    assert await me(client) == (status.HTTP_401_UNAUTHORIZED, LOGIN_REQUIRED)


async def test_deleted_account_loses_the_session(client: AsyncClient, engine: AsyncEngine) -> None:
    await register(client, "juan_99")
    async with engine.begin() as connection:
        await connection.execute(text("DELETE FROM users"))

    assert await me(client) == (status.HTTP_401_UNAUTHORIZED, LOGIN_REQUIRED)
