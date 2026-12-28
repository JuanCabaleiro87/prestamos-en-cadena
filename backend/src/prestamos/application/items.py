"""Casos de uso de los objetos: crearlos y listar las categorías (RN-09 a RN-12)."""

from dataclasses import dataclass
from uuid import UUID, uuid7

from prestamos.domain.groups import GroupNotFoundError
from prestamos.domain.items import (
    Category,
    Item,
    ItemState,
    UnknownCategoryError,
    normalize_image_url,
    normalize_item_description,
    normalize_item_name,
)
from prestamos.domain.users import User
from prestamos.ports.clock import Clock
from prestamos.ports.groups import GroupRepository
from prestamos.ports.items import CategoryRepository, ItemRepository


@dataclass(frozen=True)
class ItemPorts:
    """Los puertos que usan los casos de uso de objetos, en un solo parámetro."""

    items: ItemRepository
    categories: CategoryRepository
    groups: GroupRepository
    clock: Clock


@dataclass(frozen=True)
class NewItem:
    """Los datos de un objeto nuevo, tal como llegan (se normalizan al crearlo).

    `requires_approval` (`consultar`) es verdadero si no se indica (S-02).
    """

    name: str
    description: str | None
    category: str
    image_url: str | None = None
    requires_approval: bool = True


async def list_categories(*, categories: CategoryRepository) -> list[Category]:
    """El listado fijo de categorías, en su orden (S-03)."""
    return await categories.list_all()


async def create_item(
    data: NewItem, owner: User, group_id: UUID | None, *, ports: ItemPorts
) -> Item:
    """Crea un objeto disponible de `owner`, sin grupo o en uno del que es miembro."""
    item = Item(
        id=uuid7(),
        owner_id=owner.id,
        group_id=group_id,
        name=normalize_item_name(data.name),
        description=normalize_item_description(data.description),
        category=await _existing_category(data.category, ports.categories),
        image_url=normalize_image_url(data.image_url),
        requires_approval=data.requires_approval,
        state=ItemState.AVAILABLE,
        created_at=ports.clock.now(),
    )
    if group_id is not None:
        await _ensure_member(group_id, owner.id, ports.groups)
    await ports.items.add(item)
    return item


async def _existing_category(slug: str, categories: CategoryRepository) -> str:
    if await categories.get(slug) is None:
        raise UnknownCategoryError
    return slug


async def _ensure_member(group_id: UUID, user_id: UUID, groups: GroupRepository) -> None:
    """El objeto solo puede estar en un grupo del que su dueño es miembro (RN-10).

    Si no lo es, el grupo no existe para él: el mismo 404 de las rutas de grupo.
    """
    if await groups.get_membership(group_id, user_id) is None:
        raise GroupNotFoundError
