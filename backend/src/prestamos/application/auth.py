"""Casos de uso de autenticación: registrarse, iniciar sesión y saber quién la tiene.

Cada caso de uso es una función que recibe los datos y los puertos que necesita. No
conoce HTTP ni la base: la capa HTTP le pasa los adaptadores reales y los tests, fakes.
"""

from uuid import uuid7

from prestamos.domain.users import User, normalize_username, validate_password
from prestamos.ports.clock import Clock
from prestamos.ports.security import PasswordHasher
from prestamos.ports.users import UserRepository


async def register_user(
    username: str,
    password: str,
    *,
    users: UserRepository,
    hasher: PasswordHasher,
    clock: Clock,
) -> User:
    """Crea una cuenta y la devuelve. Lanza `UsernameTakenError` si el nombre ya existe."""
    normalized = normalize_username(username)
    validate_password(password)
    user = User(
        # UUID v7: empieza con la fecha de creación, así los ids quedan ordenados por fecha.
        id=uuid7(),
        username=normalized,
        password_hash=await hasher.hash(password),
        created_at=clock.now(),
    )
    await users.add(user)
    return user
