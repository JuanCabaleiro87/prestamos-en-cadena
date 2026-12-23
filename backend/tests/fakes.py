"""Implementaciones en memoria de los puertos, para probar los casos de uso sin base.

Cada fake cumple su puerto por estructura (tienen los mismos métodos), sin heredar de él.
Al final del archivo, pyright verifica que de verdad lo cumplen.
"""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID

from prestamos.domain.sessions import SESSION_DURATION
from prestamos.domain.users import User, UsernameTakenError
from prestamos.ports.clock import Clock
from prestamos.ports.security import PasswordHasher, SessionTokens
from prestamos.ports.users import UserRepository

# Hora fija de los tests que no la avanzan.
NOW = datetime(2026, 12, 23, 18, 30, tzinfo=UTC)


class InMemoryUserRepository:
    def __init__(self) -> None:
        self.users: dict[UUID, User] = {}

    async def get_by_id(self, user_id: UUID) -> User | None:
        return self.users.get(user_id)

    async def get_by_username(self, username: str) -> User | None:
        return next((user for user in self.users.values() if user.username == username), None)

    async def add(self, user: User) -> None:
        if await self.get_by_username(user.username):
            raise UsernameTakenError
        self.users[user.id] = replace(user)


class FakePasswordHasher:
    """Hash instantáneo y reversible a simple vista: solo sirve para los tests."""

    PREFIX = "hash-falso:"

    def __init__(self) -> None:
        self.dummy_verifications: list[str] = []

    async def hash(self, password: str) -> str:
        return f"{self.PREFIX}{password}"

    async def verify(self, password_hash: str, password: str) -> bool:
        return password_hash == f"{self.PREFIX}{password}"

    async def dummy_verify(self, password: str) -> None:
        self.dummy_verifications.append(password)


class FakeSessionTokens:
    """Tokens opacos guardados en memoria, con el mismo vencimiento que los reales."""

    def __init__(self) -> None:
        self._issued: dict[str, tuple[UUID, datetime]] = {}

    def issue(self, user_id: UUID, now: datetime) -> str:
        token = f"token-{len(self._issued)}"
        self._issued[token] = (user_id, now + SESSION_DURATION)
        return token

    def read(self, token: str, now: datetime) -> UUID | None:
        user_id, expires_at = self._issued.get(token, (None, now))
        return user_id if now < expires_at else None


class FixedClock:
    """Reloj que no avanza solo: el test lo mueve con `advance`."""

    def __init__(self, now: datetime) -> None:
        self.current = now

    def now(self) -> datetime:
        return self.current

    def advance(self, delta: timedelta) -> None:
        self.current += delta


def fakes_match_their_ports(
    now: datetime,
) -> tuple[UserRepository, PasswordHasher, SessionTokens, Clock]:
    """No se llama nunca: pyright falla acá si un fake deja de cumplir su puerto."""
    return InMemoryUserRepository(), FakePasswordHasher(), FakeSessionTokens(), FixedClock(now)
