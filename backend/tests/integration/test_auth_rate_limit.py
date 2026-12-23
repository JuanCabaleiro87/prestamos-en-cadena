"""Límite de intentos en el login y en el registro."""

import asyncio
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI, status
from httpx import AsyncClient

from prestamos.adapters.http.dependencies import get_password_hasher
from prestamos.config import Settings
from prestamos.main import create_app
from tests.http_client import running_client
from tests.integration.auth_helpers import FAST_HASHER, login, register

AUTH_LIMIT = 5


def app_with_auth_limit(settings: Settings, limit: str) -> FastAPI:
    app = create_app(settings.model_copy(update={"auth_rate_limit": limit}))
    app.dependency_overrides[get_password_hasher] = lambda: FAST_HASHER
    return app


@pytest.fixture
async def limited_client(test_settings: Settings) -> AsyncIterator[AsyncClient]:
    async with running_client(app_with_auth_limit(test_settings, f"{AUTH_LIMIT}/minute")) as client:
        yield client


async def test_sixth_login_in_a_minute_gets_429(limited_client: AsyncClient) -> None:
    statuses = [(await login(limited_client, "nadie")).status_code for _ in range(AUTH_LIMIT + 1)]

    assert statuses == [status.HTTP_401_UNAUTHORIZED] * AUTH_LIMIT + [
        status.HTTP_429_TOO_MANY_REQUESTS
    ]


async def test_registration_has_its_own_counter(limited_client: AsyncClient) -> None:
    for _ in range(AUTH_LIMIT):
        await login(limited_client, "nadie")

    statuses = [
        (await register(limited_client, f"usuario_{n}")).status_code for n in range(AUTH_LIMIT + 1)
    ]

    assert statuses == [status.HTTP_201_CREATED] * AUTH_LIMIT + [status.HTTP_429_TOO_MANY_REQUESTS]


async def test_attempts_are_accepted_again_after_the_window(test_settings: Settings) -> None:
    """Con un límite por segundo, para no esperar un minuto entero."""
    async with running_client(app_with_auth_limit(test_settings, "1/second")) as client:
        first = await login(client, "nadie")
        second = await login(client, "nadie")
        await asyncio.sleep(1.1)
        after_the_window = await login(client, "nadie")

    assert first.status_code == status.HTTP_401_UNAUTHORIZED
    assert second.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    assert after_the_window.status_code == status.HTTP_401_UNAUTHORIZED
