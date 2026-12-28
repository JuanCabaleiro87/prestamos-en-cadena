"""Puertos de las categorías y los objetos."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from prestamos.domain.items import Category, Item


@dataclass(frozen=True)
class ItemView:
    """Un objeto con los nombres que se muestran junto a él: dueño, categoría y grupo."""

    item: Item
    owner_username: str
    category_name: str
    group_name: str | None


class CategoryRepository(Protocol):
    async def list_all(self) -> list[Category]:
        """Las categorías, en el orden del listado (con "Otra" al final)."""
        ...

    async def get(self, slug: str) -> Category | None: ...


class ItemRepository(Protocol):
    async def add(self, item: Item) -> None: ...

    async def update(self, item: Item) -> None: ...

    async def delete(self, item_id: UUID) -> None: ...

    async def get(self, item_id: UUID) -> Item | None: ...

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
