"""Casos de uso de autenticación: registrarse, iniciar sesión y saber quién la tiene.

Cada caso de uso es una función que recibe los datos y los puertos que necesita. No
conoce HTTP ni la base: la capa HTTP le pasa los adaptadores reales y los tests, fakes.
"""

from uuid import uuid7

from prestamos.domain.users import (
    InvalidCredentialsError,
    InvalidUsernameError,
    User,
    normalize_username,
    validate_password,
)
from prestamos.ports.clock import Clock
from prestamos.ports.security import PasswordHasher, SessionTokens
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


async def authenticate(
    username: str,
    password: str,
    *,
    users: UserRepository,
    hasher: PasswordHasher,
) -> User:
    """Devuelve el usuario si las credenciales son correctas.

    Si no lo son, lanza siempre el mismo `InvalidCredentialsError`, exista o no el usuario.
    Cuando no existe, igual verifica la contraseña contra un hash de relleno, para que la
    respuesta tarde lo mismo y su duración no revele qué usuarios existen.
    """
    try:
        user = await users.get_by_username(normalize_username(username))
    except InvalidUsernameError:
        user = None
    if user is None:
        await hasher.dummy_verify(password)
        raise InvalidCredentialsError
    if not await hasher.verify(user.password_hash, password):
        raise InvalidCredentialsError
    return user


def open_session(user: User, *, tokens: SessionTokens, clock: Clock) -> str:
    """Emite el token de una sesión nueva, que vence a los 7 días (`SESSION_DURATION`)."""
    return tokens.issue(user.id, clock.now())


async def get_current_user(
    token: str,
    *,
    users: UserRepository,
    tokens: SessionTokens,
    clock: Clock,
) -> User | None:
    """Devuelve el dueño de la sesión, o `None` si el token no sirve o la cuenta ya no existe.

    El usuario se lee de la base en cada request: si la cuenta se borra, la sesión deja de
    servir aunque el token todavía no haya vencido.
    """
    user_id = tokens.read(token, clock.now())
    if user_id is None:
        return None
    return await users.get_by_id(user_id)
