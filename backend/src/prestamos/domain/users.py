"""Cuentas de usuario: el usuario y sus reglas (RN-01).

No hay roles globales (RN-02): los permisos dependen de la relación con cada recurso.
"""

import re
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from prestamos.domain.errors import DomainError

USERNAME_MIN_LENGTH = 3
USERNAME_MAX_LENGTH = 20
# Letras sin acentos, números y guión bajo.
USERNAME_PATTERN = r"^[A-Za-z0-9_]+$"
PASSWORD_MIN_LENGTH = 8
# argon2 no tiene el límite de 72 bytes de bcrypt; el tope evita hashear textos enormes.
PASSWORD_MAX_LENGTH = 128

_USERNAME_REGEX = re.compile(USERNAME_PATTERN)


@dataclass(frozen=True)
class User:
    """Una cuenta. `username` siempre está normalizado (en minúsculas)."""

    id: UUID
    username: str
    password_hash: str
    created_at: datetime


class InvalidUsernameError(DomainError):
    message = (
        f"El usuario tiene que tener entre {USERNAME_MIN_LENGTH} y {USERNAME_MAX_LENGTH} "
        "caracteres, y solo letras sin acentos, números o guión bajo."
    )


class InvalidPasswordError(DomainError):
    message = (
        f"La contraseña tiene que tener entre {PASSWORD_MIN_LENGTH} y {PASSWORD_MAX_LENGTH} "
        "caracteres."
    )


class UsernameTakenError(DomainError):
    message = "Ese usuario ya está tomado. Probá con otro."


class InvalidCredentialsError(DomainError):
    message = "Usuario o contraseña incorrectos."


def normalize_username(raw: str) -> str:
    """Valida el nombre de usuario y lo devuelve en minúsculas.

    Se guarda y se busca siempre en minúsculas, así `Juan` y `juan` son el mismo usuario.
    """
    if not USERNAME_MIN_LENGTH <= len(raw) <= USERNAME_MAX_LENGTH:
        raise InvalidUsernameError
    # fullmatch y no match: con match, `$` acepta un salto de línea al final ("juan\n").
    if not _USERNAME_REGEX.fullmatch(raw):
        raise InvalidUsernameError
    return raw.lower()


def validate_password(raw: str) -> None:
    """Valida el largo de la contraseña. No hay reglas de composición."""
    if not PASSWORD_MIN_LENGTH <= len(raw) <= PASSWORD_MAX_LENGTH:
        raise InvalidPasswordError


class UserNotFoundError(DomainError):
    message = "No existe ningún usuario con ese nombre."
