"""Puertos de seguridad: hash de contraseñas y tokens de sesión."""

from datetime import datetime
from typing import Protocol
from uuid import UUID


class PasswordHasher(Protocol):
    """Hashea y verifica contraseñas. Es async porque el cálculo corre fuera del event loop."""

    async def hash(self, password: str) -> str: ...

    async def verify(self, password_hash: str, password: str) -> bool: ...

    async def dummy_verify(self, password: str) -> None:
        """Hace una verificación que no sirve para nada, contra un hash de relleno.

        Se usa cuando el usuario no existe, para que el login tarde lo mismo y su duración
        no revele qué usuarios existen.
        """
        ...


class SessionTokens(Protocol):
    """Emite y lee los tokens de sesión. `now` sale del reloj inyectado."""

    def issue(self, user_id: UUID, now: datetime) -> str: ...

    def read(self, token: str, now: datetime) -> UUID | None:
        """Devuelve el id del usuario, o `None` si el token es inválido, está alterado o venció."""
        ...
