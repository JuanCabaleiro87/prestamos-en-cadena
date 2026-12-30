"""Objetos que se prestan dentro de los grupos (RN-09 a RN-14).

Cada objeto tiene un único dueño, que es el único que lo crea, lo edita y lo elimina.
"""

from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from urllib.parse import urlsplit
from uuid import UUID

from prestamos.domain.custody import days_between
from prestamos.domain.errors import DomainError

ITEM_NAME_MIN_LENGTH = 2
ITEM_NAME_MAX_LENGTH = 60
ITEM_DESCRIPTION_MAX_LENGTH = 300
IMAGE_URL_MAX_LENGTH = 500
_IMAGE_URL_SCHEMES = frozenset({"http", "https"})


class ItemState(StrEnum):
    """Dónde está el objeto (RN-14). Las transiciones son métodos de `Item`:

        AVAILABLE ──start_transfer()──▶ IN_TRANSFER ──hand_over(to)──▶ LENT
        LENT      ──start_transfer()──▶ IN_TRANSFER
        IN_TRANSFER ──end_transfer()──▶ AVAILABLE (lo tiene el dueño) o LENT (no)
    IN_TRANSFER ──hand_over(owner)──▶ AVAILABLE (la devolución, sin reclamo)

    Reclamado (RN-15) no es un estado: es una marca que se suma a cualquiera de ellos.
    """

    AVAILABLE = "available"  # lo tiene el dueño
    LENT = "lent"  # lo tiene otro miembro
    IN_TRANSFER = "in_transfer"  # tiene un pedido o una entrega en curso


class ItemAction(StrEnum):
    """Lo que un usuario puede hacer con un objeto, además de verlo."""

    REQUEST = "request"
    RETURN = "return"
    RECLAIM = "reclaim"


@dataclass(frozen=True)
class Category:
    """Una categoría del listado fijo (S-03). `slug` es su identificador estable."""

    slug: str
    name: str


@dataclass(frozen=True)
class Item:
    """Un objeto. Sin `group_id` no está en ningún grupo y solo lo ve su dueño (S-04).

    `holder_id` es quien lo tiene ahora: no se guarda, se deduce de la cadena de custodia
    (RN-28). Sin eventos, lo tiene su dueño. `requires_approval` es el campo `consultar`
    del brief (RN-12, RN-13). `reclaimed_at` marca cuándo lo reclamó el dueño (RN-24), y
    se borra cuando el objeto vuelve a sus manos. `returning`, como `holder_id`, no se
    guarda: es verdadero si el traspaso en curso es una devolución. `last_handover_at`
    tampoco: es la fecha del último evento de la cadena, o `None` si nunca cambió de mano.
    """

    id: UUID
    owner_id: UUID
    holder_id: UUID
    group_id: UUID | None
    name: str
    description: str | None
    category: str
    image_url: str | None
    requires_approval: bool
    state: ItemState
    created_at: datetime
    reclaimed_at: datetime | None = None
    returning: bool = False
    last_handover_at: datetime | None = None

    @property
    def held_since(self) -> datetime:
        """Desde cuándo lo tiene quien lo tiene: la última entrega, o la creación."""
        return self.last_handover_at or self.created_at

    @property
    def reclaimed(self) -> bool:
        return self.reclaimed_at is not None

    def start_transfer(self) -> Item:
        """Al pedirse, el objeto pasa a en traspaso, todavía con quien lo tiene (RN-19a)."""
        if self.state is ItemState.IN_TRANSFER:
            raise ItemAlreadyRequestedError
        return replace(self, state=ItemState.IN_TRANSFER)

    def end_transfer(self) -> Item:
        """Un traspaso rechazado o cancelado deja el objeto como estaba (RN-20, RN-23a).

        No hace falta recordar el estado anterior: quién lo tiene no cambió (RN-21).
        """
        self._ensure_in_transfer()
        state = ItemState.AVAILABLE if self.holder_id == self.owner_id else ItemState.LENT
        return replace(self, state=state)

    def hand_over(self, to: UUID) -> Item:
        """La entrega confirmada cambia quién lo tiene (RN-22).

        A otro miembro, el objeto queda prestado. Al dueño (la devolución), vuelve a estar
        disponible y deja de estar reclamado (RN-26).
        """
        self._ensure_in_transfer()
        if to == self.owner_id:
            return replace(self, holder_id=to, state=ItemState.AVAILABLE, reclaimed_at=None)
        return replace(self, holder_id=to, state=ItemState.LENT)

    def held_days_for(self, user_id: UUID, now: datetime) -> int | None:
        """El contador de RN-29: cuántos días lleva con el objeto quien lo tiene.

        Solo para el dueño (RN-29a), y solo si el objeto no está en sus manos.
        """
        if user_id != self.owner_id or self.holder_id == self.owner_id:
            return None
        return days_between(self.held_since, now)

    def actions_for(self, user_id: UUID) -> tuple[ItemAction, ...]:
        """Lo que `user_id` puede hacer ahora, para que la interfaz no repita las reglas.

        Pedir, con las reglas de `ensure_requestable`; devolver, quien lo tiene si no es
        el dueño (RN-25); reclamar, el dueño si no lo tiene ni lo reclamó (RN-24). Con una
        devolución en curso no queda nada por hacer: solo confirmarla o cancelarla.
        """
        if self.returning:
            return ()
        away = self.holder_id != self.owner_id
        if user_id == self.owner_id:
            return (ItemAction.RECLAIM,) if away and not self.reclaimed else ()
        if user_id == self.holder_id:
            return (ItemAction.RETURN,)
        if self.state is ItemState.IN_TRANSFER or self.reclaimed:
            return ()
        return (ItemAction.REQUEST,)

    def mark_reclaimed(self, now: datetime) -> Item:
        """El dueño lo reclama: el objeto se queda con quien lo tiene, marcado (RN-24)."""
        return replace(self, reclaimed_at=now)

    def _ensure_in_transfer(self) -> None:
        if self.state is not ItemState.IN_TRANSFER:
            raise ItemNotInTransferError


class ItemNotFoundError(DomainError):
    """El objeto no existe, o el usuario no lo puede ver: para él es lo mismo."""

    message = "Ese objeto no existe (o no lo podés ver)."


class NotItemOwnerError(DomainError):
    message = "Solo el dueño del objeto puede hacer eso."


class NotItemHolderError(DomainError):
    message = "Solo quien tiene el objeto lo puede devolver."


class UnknownCategoryError(DomainError):
    message = "Esa categoría no existe: elegí una del listado."


class ItemNotWithOwnerError(DomainError):
    message = "Primero el objeto tiene que volver a tus manos."


class OwnItemRequestError(DomainError):
    message = "Ese objeto ya es tuyo: no hace falta pedírselo a nadie."


class AlreadyHoldingItemError(DomainError):
    message = "Ese objeto ya lo tenés vos."


class ItemAlreadyRequestedError(DomainError):
    message = "Llegaste tarde: alguien ya pidió ese objeto. Probá cuando termine el traspaso."


class ItemReclaimedError(DomainError):
    message = "Su dueño lo reclamó: ahora solo puede volver a él."


class ItemNotInTransferError(DomainError):
    message = "Ese objeto no tiene un traspaso en curso."


def ensure_requestable(item: Item, requester_id: UUID) -> None:
    """Un objeto no se pide si es propio, si ya se tiene (S-09), si está en traspaso o si
    está reclamado (RN-18).

    El orden importa: a quien pide su propio objeto le sirve más saber que es suyo.
    """
    if item.owner_id == requester_id:
        raise OwnItemRequestError
    if item.holder_id == requester_id:
        raise AlreadyHoldingItemError
    if item.reclaimed:
        raise ItemReclaimedError
    if item.state is ItemState.IN_TRANSFER:
        raise ItemAlreadyRequestedError


def ensure_with_owner(item: Item) -> None:
    """Eliminar, cambiar de grupo o quitar del grupo exige que lo tenga el dueño (RN-11)."""
    if item.state is not ItemState.AVAILABLE:
        raise ItemNotWithOwnerError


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
