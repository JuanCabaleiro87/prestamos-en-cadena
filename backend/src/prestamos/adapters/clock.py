"""Reloj real del sistema."""

from datetime import UTC, datetime


class SystemClock:
    """Implementa el puerto `Clock`. En los tests se reemplaza por un reloj fijo."""

    def now(self) -> datetime:
        return datetime.now(UTC)
