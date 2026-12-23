"""Datos y pasos repetidos de los tests de autenticación."""

from httpx import AsyncClient, Response

PASSWORD = "una-clave-larga"
SESSION_COOKIE = "session"


async def register(client: AsyncClient, username: str, password: str = PASSWORD) -> Response:
    return await client.post(
        "/api/auth/register", json={"username": username, "password": password}
    )


async def login(client: AsyncClient, username: str, password: str = PASSWORD) -> Response:
    return await client.post("/api/auth/login", json={"username": username, "password": password})
