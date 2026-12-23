"""Headers de seguridad en todas las respuestas de la API."""

from httpx import AsyncClient, Response

SWAGGER_CDN = "https://cdn.jsdelivr.net"


def assert_security_headers(response: Response) -> None:
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]


async def test_health_response_includes_security_headers(client: AsyncClient) -> None:
    response = await client.get("/api/health")

    assert_security_headers(response)
    assert response.headers["Content-Security-Policy"].startswith("default-src 'none'")


async def test_not_found_response_includes_security_headers(client: AsyncClient) -> None:
    response = await client.get("/api/no-existe")

    assert response.status_code == 404
    assert_security_headers(response)


async def test_docs_allow_swagger_ui_assets_from_its_cdn(client: AsyncClient) -> None:
    response = await client.get("/api/docs")

    assert response.status_code == 200
    assert_security_headers(response)
    assert SWAGGER_CDN in response.headers["Content-Security-Policy"]
