"""Dependencias de FastAPI compartidas por los routers."""

from collections.abc import AsyncIterator

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """Entrega una sesión de base por request y la cierra al terminar.

    La fábrica de sesiones se crea en el arranque de la app (lifespan) y vive en `app.state`.
    """
    session_factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async with session_factory() as session:
        yield session
