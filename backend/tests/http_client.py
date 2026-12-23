"""Cliente HTTP en memoria para los tests."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient


@asynccontextmanager
async def running_client(app: FastAPI) -> AsyncGenerator[AsyncClient]:
    """Cliente HTTP que llama a la app en memoria, sin levantar un servidor.

    `ASGITransport` no ejecuta el lifespan de la app (arranque y apagado), así que se
    ejecuta acá: crea el engine de la base antes de usar el cliente y lo cierra después.
    """
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
    ):
        yield client
