"""Fixtures compartidas por todos los tests.

pytest descubre este archivo solo: las fixtures definidas acá se pueden pedir como
parámetro en cualquier test, sin importarlas.
"""

from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from prestamos.config import Settings, get_settings
from prestamos.main import create_app


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    """Configuración de los tests: la misma de siempre, pero contra la base de tests."""
    settings = get_settings()
    test_url = settings.database_url_test
    if not test_url:
        pytest.fail("Falta DATABASE_URL_TEST: los tests nunca usan la base de desarrollo.")
    if test_url == settings.database_url:
        pytest.fail("DATABASE_URL_TEST apunta a la misma base que DATABASE_URL.")
    return settings.model_copy(update={"database_url": test_url})


@pytest.fixture
def app(test_settings: Settings) -> FastAPI:
    """Una app nueva por test, para que los `dependency_overrides` no se filtren entre tests."""
    return create_app(test_settings)


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    """Cliente HTTP que llama a la app en memoria, sin levantar un servidor.

    `ASGITransport` no ejecuta el lifespan de la app (arranque y apagado), así que se
    ejecuta acá: crea el engine de la base antes del test y lo cierra después.
    """
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
    ):
        yield client
