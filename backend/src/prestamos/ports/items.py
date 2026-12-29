"""Puertos de las categorías y los objetos."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from prestamos.domain.items import Category, Item


@dataclass(frozen=True)
class ItemView:
    """Un objeto con los nombres que se muestran junto a él: dueño, tenedor, categoría y grupo."""

    item: Item
    owner_username: str
    holder_username: str
    category_name: str
    group_name: str | None


class CategoryRepository(Protocol):
    async def list_all(self) -> list[Category]:
        """Las categorías, en el orden del listado (con "Otra" al final)."""
        ...

    async def get(self, slug: str) -> Category | None: ...


class ItemRepository(Protocol):
    """Los objetos eliminados no existen para ningún método: solo quedan en la base para
    conservar su cadena de custodia (RN-28). Quién tiene cada objeto (`holder_id`) se
    deduce de esa cadena, así que `update` no lo cambia.
    """

    async def add(self, item: Item) -> None: ...

    async def update(self, item: Item) -> None: ...

    async def delete(self, item_id: UUID, now: datetime) -> None:
        """Borrado lógico: el objeto deja de existir, pero su historial queda."""
        ...

    async def get(self, item_id: UUID) -> Item | None: ...

    async def get_for_update(self, item_id: UUID) -> Item | None:
        """El objeto bloqueado hasta el final de la transacción (ver ADR 0006).

        Todo lo que cambia un objeto o su pedido empieza por acá, así las operaciones
        simultáneas sobre un mismo objeto se ordenan de a una.
        """
        ...

    async def lock_owned_in_group(self, group_id: UUID, owner_id: UUID) -> None:
        """Bloquea los objetos de `owner_id` en `group_id`, antes de verificar RN-08."""
        ...

    async def get_view(self, item_id: UUID) -> ItemView | None: ...

    async def list_for_owner(self, owner_id: UUID) -> list[ItemView]:
        """Los objetos del dueño, ordenados por nombre."""
        ...

    async def list_for_group(self, group_id: UUID) -> list[ItemView]:
        """Los objetos que están en el grupo, de todos sus miembros, ordenados por nombre."""
        ...

    async def remove_from_group(self, group_id: UUID, owner_id: UUID) -> None:
        """Deja sin grupo los objetos de `owner_id` que están en `group_id` (S-04)."""
        ...
