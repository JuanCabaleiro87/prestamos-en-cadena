"""Dependencias de FastAPI compartidas por los routers."""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """Entrega una sesión de base por request, dentro de una transacción.

    Si el endpoint termina bien, la transacción se confirma; si lanza una excepción
    (incluidas las `HTTPException` y los errores de dominio), se revierte.
    La fábrica de sesiones se crea en el arranque de la app (lifespan) y vive en `app.state`.
    """
    session_factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async with session_factory() as session, session.begin():
        yield session


# `scope="function"` cierra la dependencia (y hace el commit) antes de enviar la respuesta:
# si el commit falla, el cliente recibe un 500 y no un 201 de algo que no se guardó.
DbSession = Annotated[AsyncSession, Depends(get_session, scope="function")]
