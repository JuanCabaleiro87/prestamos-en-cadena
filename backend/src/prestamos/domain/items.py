"""Objetos que se prestan dentro de los grupos (RN-09 a RN-14).

Cada objeto tiene un único dueño, que es el único que lo crea, lo edita y lo elimina.
"""

from prestamos.domain.errors import DomainError

ITEM_NAME_MIN_LENGTH = 2
ITEM_NAME_MAX_LENGTH = 60
ITEM_DESCRIPTION_MAX_LENGTH = 300


class InvalidItemNameError(DomainError):
    message = (
        f"El nombre del objeto tiene que tener entre {ITEM_NAME_MIN_LENGTH} y "
        f"{ITEM_NAME_MAX_LENGTH} caracteres."
    )


class InvalidItemDescriptionError(DomainError):
    message = f"La descripción puede tener hasta {ITEM_DESCRIPTION_MAX_LENGTH} caracteres."


def normalize_item_name(raw: str) -> str:
    """Quita los espacios de los extremos y valida el largo del nombre."""
    name = raw.strip()
    if not ITEM_NAME_MIN_LENGTH <= len(name) <= ITEM_NAME_MAX_LENGTH:
        raise InvalidItemNameError
    return name


def normalize_item_description(raw: str | None) -> str | None:
    """Quita los espacios de los extremos; una descripción vacía queda como `None`."""
    if raw is None:
        return None
    description = raw.strip()
    if len(description) > ITEM_DESCRIPTION_MAX_LENGTH:
        raise InvalidItemDescriptionError
    return description or None
