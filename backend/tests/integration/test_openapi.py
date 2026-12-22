"""Documentación OpenAPI generada por FastAPI."""

from httpx import AsyncClient


async def test_openapi_spec_is_published_and_includes_health(client: AsyncClient) -> None:
    response = await client.get("/api/openapi.json")

    assert response.status_code == 200
    spec = response.json()
    assert spec["info"]["title"] == "Préstamos en cadena"
    assert "/api/health" in spec["paths"]
