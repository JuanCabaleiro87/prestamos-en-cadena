"""Verificación de que la base responde, para el health check."""

import asyncio

import structlog
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from structlog.typing import FilteringBoundLogger

HEALTH_CHECK_TIMEOUT_SECONDS = 2

logger: FilteringBoundLogger = structlog.get_logger()


async def database_is_reachable(session: AsyncSession) -> bool:
    """Ejecuta `SELECT 1` con un timeout corto. Nunca lanza: devuelve si la base respondió."""
    try:
        async with asyncio.timeout(HEALTH_CHECK_TIMEOUT_SECONDS):
            await session.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError, TimeoutError) as exc:
        # Solo el tipo de error: el mensaje puede incluir la cadena de conexión.
        logger.warning("database_unreachable", error=type(exc).__name__)
        return False
    return True
