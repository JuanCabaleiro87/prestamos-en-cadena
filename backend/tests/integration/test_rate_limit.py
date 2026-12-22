"""Rate limiting global por IP."""

from collections.abc import AsyncIterator

import pytest
from httpx import AsyncClient

from prestamos.config import Settings
from prestamos.main import create_app
from tests.http_client import running_client

LIMIT = 2


@pytest.fixture
async def limited_client(test_settings: Settings) -> AsyncIterator[AsyncClient]:
    settings = test_settings.model_copy(update={"rate_limit_default": f"{LIMIT}/minute"})
    async with running_client(create_app(settings)) as client:
        yield client


async def test_requests_over_the_limit_get_429(limited_client: AsyncClient) -> None:
    statuses = [(await limited_client.get("/api/openapi.json")).status_code for _ in range(3)]

    assert statuses == [200, 200, 429]


async def test_health_check_is_exempt_from_the_limit(limited_client: AsyncClient) -> None:
    statuses = [(await limited_client.get("/api/health")).status_code for _ in range(LIMIT + 2)]

    assert statuses == [200] * (LIMIT + 2)
