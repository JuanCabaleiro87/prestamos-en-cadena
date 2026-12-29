"""Grupos de préstamo y sus membresías (RN-03 a RN-08a).

Quien crea un grupo es su administrador y también su primer miembro. No hay roles
globales: ser administrador es una relación con un grupo concreto (RN-02, RN-04).
"""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from prestamos.domain.errors import DomainError

GROUP_NAME_MIN_LENGTH = 3
GROUP_NAME_MAX_LENGTH = 50
# El mismo tope que la descripción de los objetos (S-05).
GROUP_DESCRIPTION_MAX_LENGTH = 300


@dataclass(frozen=True)
class Group:
    """Un grupo de préstamo. `admin_id` es quien lo creó y lo administra."""

    id: UUID
    name: str
    description: str | None
    admin_id: UUID
    created_at: datetime


@dataclass(frozen=True)
class Membership:
    """La pertenencia de un usuario a un grupo, desde `joined_at`."""

    group_id: UUID
    user_id: UUID
    joined_at: datetime


class InvalidGroupNameError(DomainError):
    message = (
        f"El nombre del grupo tiene que tener entre {GROUP_NAME_MIN_LENGTH} y "
        f"{GROUP_NAME_MAX_LENGTH} caracteres."
    )


class InvalidGroupDescriptionError(DomainError):
    message = f"La descripción puede tener hasta {GROUP_DESCRIPTION_MAX_LENGTH} caracteres."


def normalize_group_name(raw: str) -> str:
    """Quita los espacios de los extremos y valida el largo del nombre."""
    name = raw.strip()
    if not GROUP_NAME_MIN_LENGTH <= len(name) <= GROUP_NAME_MAX_LENGTH:
        raise InvalidGroupNameError
    return name


def normalize_group_description(raw: str | None) -> str | None:
    """Quita los espacios de los extremos; una descripción vacía queda como `None`."""
    if raw is None:
        return None
    description = raw.strip()
    if len(description) > GROUP_DESCRIPTION_MAX_LENGTH:
        raise InvalidGroupDescriptionError
    return description or None


class GroupNotFoundError(DomainError):
    """El grupo no existe, o el usuario no es miembro: para él es lo mismo."""

    message = "Ese grupo no existe (o no sos parte)."


class NotGroupAdminError(DomainError):
    message = "Solo el administrador del grupo puede hacer eso."


class MemberNotFoundError(DomainError):
    message = "Esa persona no es miembro del grupo."


class AdminCannotLeaveError(DomainError):
    message = (
        "El administrador no puede dejar su grupo: sin vos, ¿quién invita a los demás? "
        "(Por ahora no se puede pasar la administración a otro.)"
    )


class MemberHasItemsInPlayError(DomainError):
    message = (
        "Primero hay que devolver todo: no se puede dejar el grupo con objetos de otros "
        "en tu poder, con objetos propios prestados ni con un pedido en curso."
    )


def ensure_can_leave(group: Group, user_id: UUID) -> None:
    """El administrador no puede salir de su grupo ni quitarse a sí mismo (RN-08a)."""
    if user_id == group.admin_id:
        raise AdminCannotLeaveError


def ensure_nothing_in_play(*, has_items_in_play: bool) -> None:
    """No se deja un grupo con objetos en juego (RN-08): de otros, propios prestados o
    con un pedido en curso.

    Se aplica al salir y al ser quitado. Qué cuenta como objeto en juego lo decide el
    puerto `ItemsInPlay`; acá solo vive la regla.
    """
    if has_items_in_play:
        raise MemberHasItemsInPlayError
