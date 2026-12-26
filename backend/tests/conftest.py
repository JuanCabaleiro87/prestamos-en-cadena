"""Fixtures compartidas por todos los tests.

pytest descubre este archivo solo: las fixtures definidas acá se pueden pedir como
parámetro en cualquier test, sin importarlas.
"""

from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from httpx import AsyncClient

from prestamos.config import Settings, get_settings
from prestamos.main import create_app
from tests.http_client import running_client


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    """Configuración de los tests: la misma de siempre, pero contra la base de tests."""
    settings = get_settings()
    test_url = settings.database_url_test
    if not test_url:
        pytest.fail("Falta DATABASE_URL_TEST: los tests nunca usan la base de desarrollo.")
    if test_url == settings.database_url:
        pytest.fail("DATABASE_URL_TEST apunta a la misma base que DATABASE_URL.")
    # El cliente de los tests usa http, y una cookie Secure solo viaja por https.
    return settings.model_copy(update={"database_url": test_url, "session_cookie_secure": False})


@pytest.fixture
def app(test_settings: Settings) -> FastAPI:
    """Una app nueva por test, para que los `dependency_overrides` no se filtren entre tests."""
    return create_app(test_settings)


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with running_client(app) as client:
        yield client
