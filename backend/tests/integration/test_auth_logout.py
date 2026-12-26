"""Cierre de sesión."""

from fastapi import status
from httpx import AsyncClient

from tests.integration.auth_helpers import SESSION_COOKIE, register


def clears_the_cookie(set_cookie: str) -> bool:
    return set_cookie.startswith(f'{SESSION_COOKIE}=""') and "Max-Age=0" in set_cookie


async def test_logout_with_a_session(client: AsyncClient) -> None:
    await register(client, "juan_99")

    response = await client.post("/api/auth/logout")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert clears_the_cookie(response.headers["set-cookie"])
    assert (await client.get("/api/auth/me")).status_code == status.HTTP_401_UNAUTHORIZED


async def test_logout_without_a_session(client: AsyncClient) -> None:
    response = await client.post("/api/auth/logout")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert clears_the_cookie(response.headers["set-cookie"])
