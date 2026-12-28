"""Objetos que se prestan dentro de los grupos (RN-09 a RN-14).

Cada objeto tiene un único dueño, que es el único que lo crea, lo edita y lo elimina.
"""

from urllib.parse import urlsplit

from prestamos.domain.errors import DomainError

ITEM_NAME_MIN_LENGTH = 2
ITEM_NAME_MAX_LENGTH = 60
ITEM_DESCRIPTION_MAX_LENGTH = 300
IMAGE_URL_MAX_LENGTH = 500
_IMAGE_URL_SCHEMES = frozenset({"http", "https"})


class InvalidItemNameError(DomainError):
    message = (
        f"El nombre del objeto tiene que tener entre {ITEM_NAME_MIN_LENGTH} y "
        f"{ITEM_NAME_MAX_LENGTH} caracteres."
    )


class InvalidItemDescriptionError(DomainError):
    message = f"La descripción puede tener hasta {ITEM_DESCRIPTION_MAX_LENGTH} caracteres."


class InvalidImageUrlError(DomainError):
    message = (
        f"La imagen tiene que ser una dirección http o https de hasta {IMAGE_URL_MAX_LENGTH} "
        "caracteres."
    )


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


def normalize_image_url(raw: str | None) -> str | None:
    """Quita los espacios de los extremos; una imagen vacía queda como `None`.

    Solo se aceptan direcciones http o https con un host, así una URL como
    `javascript:` o `data:` nunca llega a mostrarse en la interfaz.
    """
    if raw is None:
        return None
    url = raw.strip()
    if not url:
        return None
    if len(url) > IMAGE_URL_MAX_LENGTH:
        raise InvalidImageUrlError
    parts = urlsplit(url)
    if parts.scheme not in _IMAGE_URL_SCHEMES or not parts.hostname:
        raise InvalidImageUrlError
    return url
