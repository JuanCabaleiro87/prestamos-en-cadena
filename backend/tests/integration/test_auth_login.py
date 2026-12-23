"""Inicio de sesión."""

import pytest
from fastapi import status
from httpx import AsyncClient

from tests.integration.auth_helpers import PASSWORD, SESSION_COOKIE, login, register

WRONG_CREDENTIALS = {"detail": "Usuario o contraseña incorrectos."}


@pytest.fixture(autouse=True)
async def juan(client: AsyncClient) -> None:
    await register(client, "juan_99")
    client.cookies.clear()


async def test_correct_credentials_regardless_of_case(client: AsyncClient) -> None:
    response = await login(client, "JUAN_99")

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["username"] == "juan_99"
    assert set(response.json()) == {"id", "username"}
    assert "HttpOnly" in response.headers["set-cookie"]
    assert response.cookies[SESSION_COOKIE] not in response.text


@pytest.mark.parametrize(
    ("username", "password"),
    [("nadie", PASSWORD), ("juan_99", "otra-clave-larga"), ("x", PASSWORD)],
    ids=["usuario-inexistente", "contraseña-incorrecta", "usuario-mal-formado"],
)
async def test_wrong_credentials_get_the_same_answer(
    client: AsyncClient, username: str, password: str
) -> None:
    response = await login(client, username, password)

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json() == WRONG_CREDENTIALS
    assert "set-cookie" not in response.headers


async def test_only_json_bodies_are_accepted(client: AsyncClient) -> None:
    """Un formulario de otro sitio manda form-urlencoded: no tiene que poder iniciar sesión."""
    response = await client.post(
        "/api/auth/login",
        content=f"username=juan_99&password={PASSWORD}",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    assert (
        status.HTTP_400_BAD_REQUEST <= response.status_code < status.HTTP_500_INTERNAL_SERVER_ERROR
    )
    assert "set-cookie" not in response.headers
