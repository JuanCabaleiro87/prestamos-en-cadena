"""Documentación OpenAPI generada por FastAPI."""

import pytest
from httpx import AsyncClient


async def test_openapi_spec_is_published_and_includes_health(client: AsyncClient) -> None:
    response = await client.get("/api/openapi.json")

    assert response.status_code == 200
    spec = response.json()
    assert spec["info"]["title"] == "Préstamos en cadena"
    assert "/api/health" in spec["paths"]


OPENAPI_URL = "/api/openapi.json"


async def test_session_cookie_is_documented(client: AsyncClient) -> None:
    schemes = (await client.get(OPENAPI_URL)).json()["components"]["securitySchemes"]

    assert schemes["APIKeyCookie"] == {
        "type": "apiKey",
        "in": "cookie",
        "name": "session",
        "description": "Token de sesión. Lo pone el registro o el inicio de sesión.",
    }


@pytest.mark.parametrize(
    ("method", "path", "error_codes"),
    [
        ("post", "/api/auth/register", {"409", "422", "429"}),
        ("post", "/api/auth/login", {"401", "422", "429"}),
        ("get", "/api/auth/me", {"401", "429"}),
    ],
)
async def test_auth_errors_are_documented(
    client: AsyncClient, method: str, path: str, error_codes: set[str]
) -> None:
    responses = (await client.get(OPENAPI_URL)).json()["paths"][path][method]["responses"]

    assert error_codes <= set(responses)
    for code in error_codes:
        schema = responses[code]["content"]["application/json"]["schema"]["$ref"]
        expected = "ValidationErrorResponse" if code == "422" else "ErrorResponse"
        assert schema.endswith(f"/{expected}")


async def test_validation_error_schema_does_not_include_the_input(client: AsyncClient) -> None:
    """El 422 no repite lo que se mandó (ver errors.py): la documentación tampoco lo promete."""
    schemas = (await client.get(OPENAPI_URL)).json()["components"]["schemas"]

    assert set(schemas["ValidationErrorItem"]["properties"]) == {"loc", "msg", "type"}
