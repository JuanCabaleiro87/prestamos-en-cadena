"""Registro con usuario y contraseña (RN-01)."""

import asyncio

import pytest
from fastapi import status
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from prestamos.config import Settings
from prestamos.domain.sessions import SESSION_DURATION
from prestamos.main import create_app
from tests.http_client import running_client
from tests.integration.auth_helpers import PASSWORD, SESSION_COOKIE, register


async def test_successful_registration(client: AsyncClient) -> None:
    response = await register(client, "Juan_99")

    assert response.status_code == status.HTTP_201_CREATED
    body = response.json()
    assert set(body) == {"id", "username"}
    assert body["username"] == "juan_99"


async def test_registration_starts_the_session(client: AsyncClient) -> None:
    response = await register(client, "juan_99")

    cookie = response.headers["set-cookie"]
    assert cookie.startswith(f"{SESSION_COOKIE}=")
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    assert "Path=/" in cookie
    assert f"Max-Age={int(SESSION_DURATION.total_seconds())}" in cookie
    assert "Secure" not in cookie
    token = response.cookies[SESSION_COOKIE]
    assert token not in response.text


async def test_cookie_is_secure_when_configured(test_settings: Settings) -> None:
    settings = test_settings.model_copy(update={"session_cookie_secure": True})
    async with running_client(create_app(settings)) as client:
        response = await register(client, "juan_99")

    assert "Secure" in response.headers["set-cookie"]


async def test_stores_a_hash_and_not_the_password(client: AsyncClient, engine: AsyncEngine) -> None:
    await register(client, "juan_99")

    async with engine.connect() as connection:
        stored = await connection.scalar(
            text("SELECT password_hash FROM users WHERE username = 'juan_99'")
        )
    assert stored is not None
    assert stored.startswith("$argon2id$")
    assert PASSWORD not in stored


async def test_invalid_fields_get_one_error_each(client: AsyncClient) -> None:
    response = await register(client, "ab", password="corta")

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    fields = {tuple(error["loc"]) for error in response.json()["detail"]}
    assert fields == {("body", "username"), ("body", "password")}


async def test_validation_errors_do_not_echo_the_password(client: AsyncClient) -> None:
    response = await register(client, "juan_99", password="corta")

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert "corta" not in response.text


@pytest.mark.parametrize("username", ["juan perez", "josé", "a" * 21])
async def test_invalid_usernames(client: AsyncClient, username: str) -> None:
    response = await register(client, username)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


async def test_extra_fields_are_rejected(client: AsyncClient, engine: AsyncEngine) -> None:
    response = await client.post(
        "/api/auth/register",
        json={"username": "juan_99", "password": PASSWORD, "role": "admin"},
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    async with engine.connect() as connection:
        assert await connection.scalar(text("SELECT count(*) FROM users")) == 0


async def test_taken_username_regardless_of_case(client: AsyncClient) -> None:
    await register(client, "juan")

    response = await register(client, "Juan")

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {"detail": "Ese usuario ya está tomado. Probá con otro."}


async def test_simultaneous_registrations_with_the_same_name(
    client: AsyncClient, engine: AsyncEngine
) -> None:
    responses = await asyncio.gather(register(client, "mati"), register(client, "mati"))

    statuses = sorted(response.status_code for response in responses)
    assert statuses == [status.HTTP_201_CREATED, status.HTTP_409_CONFLICT]
    async with engine.connect() as connection:
        count = await connection.scalar(text("SELECT count(*) FROM users WHERE username = 'mati'"))
    assert count == 1
