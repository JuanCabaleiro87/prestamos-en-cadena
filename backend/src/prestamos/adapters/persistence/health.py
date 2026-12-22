"""Verificación de que la base responde, para el health check."""

import asyncio

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

HEALTH_CHECK_TIMEOUT_SECONDS = 2


async def database_is_reachable(session: AsyncSession) -> bool:
    """Ejecuta `SELECT 1` con un timeout corto. Nunca lanza: devuelve si la base respondió."""
    try:
        async with asyncio.timeout(HEALTH_CHECK_TIMEOUT_SECONDS):
            await session.execute(text("SELECT 1"))
    except SQLAlchemyError, OSError, TimeoutError:
        return False
    return True
