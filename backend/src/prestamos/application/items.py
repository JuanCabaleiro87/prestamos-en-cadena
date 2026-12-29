"""Casos de uso de los objetos y sus categorías (RN-09 a RN-12, RN-16)."""

from dataclasses import dataclass, replace
from uuid import UUID, uuid7

from prestamos.domain.groups import Group, GroupNotFoundError
from prestamos.domain.items import (
    Category,
    Item,
    ItemNotFoundError,
    ItemState,
    NotItemOwnerError,
    UnknownCategoryError,
    ensure_with_owner,
    normalize_image_url,
    normalize_item_description,
    normalize_item_name,
)
from prestamos.domain.users import User
from prestamos.ports.clock import Clock
from prestamos.ports.groups import GroupRepository
from prestamos.ports.items import CategoryRepository, ItemRepository, ItemView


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


@dataclass(frozen=True)
class ItemChanges:
    """Los datos que cambian al editar un objeto: `None` deja el campo como está.

    Una descripción o una imagen vacía la borra.
    """

    name: str | None = None
    description: str | None = None
    category: str | None = None
    image_url: str | None = None
    requires_approval: bool | None = None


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
        holder_id=owner.id,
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


async def edit_item(item: Item, changes: ItemChanges, *, ports: ItemPorts) -> Item:
    """Edita los datos de un objeto, que llega ya autorizado (ver `get_owned_item`).

    Se permite en cualquier estado: RN-11 restringe solo dónde está el objeto.
    """
    edited = replace(
        item,
        name=item.name if changes.name is None else normalize_item_name(changes.name),
        description=(
            item.description
            if changes.description is None
            else normalize_item_description(changes.description)
        ),
        category=(
            item.category
            if changes.category is None
            else await _existing_category(changes.category, ports.categories)
        ),
        image_url=(
            item.image_url if changes.image_url is None else normalize_image_url(changes.image_url)
        ),
        requires_approval=(
            item.requires_approval
            if changes.requires_approval is None
            else changes.requires_approval
        ),
    )
    await ports.items.update(edited)
    return edited


async def set_item_group(item: Item, group_id: UUID | None, *, ports: ItemPorts) -> Item:
    """Pone el objeto en un grupo, lo cambia de grupo o, con `None`, lo quita (RN-10).

    Solo si lo tiene su dueño (RN-11), y solo en un grupo del que el dueño es miembro.
    """
    current = await _locked(item, ports.items)
    ensure_with_owner(current)
    if group_id is not None:
        await _ensure_member(group_id, current.owner_id, ports.groups)
    moved = replace(current, group_id=group_id)
    await ports.items.update(moved)
    return moved


async def delete_item(item: Item, *, ports: ItemPorts) -> None:
    """Elimina el objeto, solo si lo tiene su dueño (RN-11).

    Es un borrado lógico: el objeto deja de existir, pero su cadena de custodia queda.
    """
    ensure_with_owner(await _locked(item, ports.items))
    await ports.items.delete(item.id, ports.clock.now())


async def get_visible_item(
    item_id: UUID, user: User, *, items: ItemRepository, groups: GroupRepository
) -> Item:
    """Devuelve el objeto si `user` es su dueño o es miembro del grupo en el que está.

    Si no, lanza `ItemNotFoundError`, el mismo error que para un objeto inexistente:
    así no se revela qué objetos existen (ver ADR 0005). Sin grupo, solo lo ve su
    dueño (S-04).
    """
    item = await items.get(item_id)
    if item is None or not await _can_see(item, user, groups):
        raise ItemNotFoundError
    return item


async def get_owned_item(
    item_id: UUID, user: User, *, items: ItemRepository, groups: GroupRepository
) -> Item:
    """Devuelve el objeto si `user` es su dueño (RN-09).

    A quien lo ve sin ser su dueño (un miembro del grupo, incluido el administrador:
    RN-05) le lanza `NotItemOwnerError`; para los demás, el objeto no existe.
    """
    item = await get_visible_item(item_id, user, items=items, groups=groups)
    if item.owner_id != user.id:
        raise NotItemOwnerError
    return item


async def view_item(item: Item, *, items: ItemRepository) -> ItemView:
    """El objeto con los nombres de su dueño, su categoría y su grupo, para mostrarlo."""
    view = await items.get_view(item.id)
    if view is None:
        raise ItemNotFoundError
    return view


async def list_my_items(owner: User, *, items: ItemRepository) -> list[ItemView]:
    """Los objetos de `owner`, por nombre, con el grupo en el que está cada uno."""
    return await items.list_for_owner(owner.id)


async def list_group_items(group: Group, *, items: ItemRepository) -> list[ItemView]:
    """Los objetos del grupo, de todos sus miembros, por nombre (RN-16).

    Recibe el grupo ya autorizado: quien lo pide es miembro (ver `get_member_group`).
    """
    return await items.list_for_group(group.id)


async def _locked(item: Item, items: ItemRepository) -> Item:
    """El objeto releído con su lock: si se pidió mientras tanto, ya no está disponible.

    Así mover o eliminar y pedir a la vez se ordenan (ver ADR 0006).
    """
    current = await items.get_for_update(item.id)
    if current is None:
        raise ItemNotFoundError
    return current


async def _can_see(item: Item, user: User, groups: GroupRepository) -> bool:
    if item.owner_id == user.id:
        return True
    return (
        item.group_id is not None
        and await groups.get_membership(item.group_id, user.id) is not None
    )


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
