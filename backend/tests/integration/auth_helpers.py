"""Datos y pasos repetidos de los tests de autenticación."""

import argon2
from httpx import AsyncClient, Response

from prestamos.adapters.security.passwords import Argon2PasswordHasher

PASSWORD = "una-clave-larga"
SESSION_COOKIE = "session"

# argon2 con parámetros mínimos: el real tarda decenas de milisegundos por registro, y
# tiene sus propios tests unitarios.
FAST_HASHER = Argon2PasswordHasher(argon2.PasswordHasher(time_cost=1, memory_cost=8, parallelism=1))


async def register(client: AsyncClient, username: str, password: str = PASSWORD) -> Response:
    return await client.post(
        "/api/auth/register", json={"username": username, "password": password}
    )


async def login(client: AsyncClient, username: str, password: str = PASSWORD) -> Response:
    return await client.post("/api/auth/login", json={"username": username, "password": password})
