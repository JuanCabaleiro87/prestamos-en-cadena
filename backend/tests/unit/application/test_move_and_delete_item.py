"""Casos de uso: el grupo de un objeto y eliminarlo (RN-10, RN-11, S-04)."""

from dataclasses import replace
from uuid import uuid4

import pytest

from prestamos.application.groups import create_group
from prestamos.application.items import ItemPorts, delete_item, set_item_group
from prestamos.domain.groups import Group, GroupNotFoundError, Membership
from prestamos.domain.items import ItemNotFoundError, ItemNotWithOwnerError, ItemState
from prestamos.domain.users import User
from tests.fakes import NOW, Fakes, add_item, add_user


@pytest.fixture
async def lucia(fakes: Fakes) -> User:
    return await add_user(fakes.users, "lucia")


@pytest.fixture
async def workshop(lucia: User, fakes: Fakes) -> Group:
    return await create_group("Taller", None, lucia, groups=fakes.groups, clock=fakes.clock)


@pytest.fixture
async def library(lucia: User, fakes: Fakes) -> Group:
    """Grupo de mati en el que lucia es miembro común."""
    mati = await add_user(fakes.users, "mati")
    group = await create_group("Biblioteca", None, mati, groups=fakes.groups, clock=fakes.clock)
    await fakes.groups.add_member(Membership(group_id=group.id, user_id=lucia.id, joined_at=NOW))
    return group


@pytest.fixture
def two_groups(workshop: Group, library: Group) -> tuple[Group, Group]:
    """Dos grupos de los que lucia es miembro."""
    return workshop, library


async def test_put_an_item_in_a_group(
    lucia: User, workshop: Group, fakes: Fakes, item_ports: ItemPorts
) -> None:
    item = await add_item(fakes.items, lucia)

    moved = await set_item_group(item, workshop.id, ports=item_ports)

    assert moved.group_id == workshop.id
    assert await fakes.items.get(item.id) == moved


async def test_move_an_item_to_another_group(
    lucia: User, workshop: Group, library: Group, fakes: Fakes, item_ports: ItemPorts
) -> None:
    item = await add_item(fakes.items, lucia, group=workshop)

    moved = await set_item_group(item, library.id, ports=item_ports)

    assert moved.group_id == library.id


async def test_remove_an_item_from_its_group(
    lucia: User, workshop: Group, fakes: Fakes, item_ports: ItemPorts
) -> None:
    item = await add_item(fakes.items, lucia, group=workshop)

    moved = await set_item_group(item, None, ports=item_ports)

    assert moved.group_id is None
    assert await fakes.items.get(item.id) == moved


async def test_group_of_others_is_not_found(
    lucia: User, workshop: Group, fakes: Fakes, item_ports: ItemPorts
) -> None:
    pablo = await add_user(fakes.users, "pablo")
    foreign = await create_group("Ajeno", None, pablo, groups=fakes.groups, clock=fakes.clock)
    item = await add_item(fakes.items, lucia, group=workshop)

    for group_id in (foreign.id, uuid4()):
        with pytest.raises(GroupNotFoundError):
            await set_item_group(item, group_id, ports=item_ports)

    assert await fakes.items.get(item.id) == item


@pytest.mark.parametrize("state", [ItemState.LENT, ItemState.IN_TRANSFER])
async def test_item_away_from_its_owner_stays_where_it_is(
    state: ItemState,
    lucia: User,
    two_groups: tuple[Group, Group],
    fakes: Fakes,
    item_ports: ItemPorts,
) -> None:
    current, other = two_groups
    item = await add_item(fakes.items, lucia, group=current, state=state)

    for group_id in (other.id, None):
        with pytest.raises(ItemNotWithOwnerError):
            await set_item_group(item, group_id, ports=item_ports)

    assert await fakes.items.get(item.id) == item


async def test_delete_an_available_item(
    lucia: User, workshop: Group, fakes: Fakes, item_ports: ItemPorts
) -> None:
    item = await add_item(fakes.items, lucia, group=workshop)

    await delete_item(item, ports=item_ports)

    assert await fakes.items.get(item.id) is None


async def test_item_away_from_its_owner_is_not_deleted(
    lucia: User, fakes: Fakes, item_ports: ItemPorts
) -> None:
    item = await add_item(fakes.items, lucia, state=ItemState.LENT)

    with pytest.raises(ItemNotWithOwnerError):
        await delete_item(item, ports=item_ports)

    assert await fakes.items.get(item.id) == item


async def test_deleted_item_disappears_from_the_listings(
    lucia: User, workshop: Group, fakes: Fakes, item_ports: ItemPorts
) -> None:
    item = await add_item(fakes.items, lucia, group=workshop)

    await delete_item(item, ports=item_ports)

    assert fakes.items.db.deleted_items == {item.id}
    assert await fakes.items.list_for_owner(lucia.id) == []
    assert await fakes.items.list_for_group(workshop.id) == []


async def test_delete_and_move_lock_the_item(
    lucia: User, workshop: Group, fakes: Fakes, item_ports: ItemPorts
) -> None:
    item = await add_item(fakes.items, lucia, group=workshop)

    await set_item_group(item, None, ports=item_ports)
    await delete_item(item, ports=item_ports)

    assert fakes.items.db.locks == [("item", item.id), ("item", item.id)]


async def test_delete_and_move_use_the_locked_item(
    lucia: User, workshop: Group, fakes: Fakes, item_ports: ItemPorts
) -> None:
    """Si el objeto se pidió mientras tanto, la versión bloqueada ya está en traspaso."""
    item = await add_item(fakes.items, lucia, group=workshop)
    await fakes.items.update(replace(item, state=ItemState.IN_TRANSFER))

    with pytest.raises(ItemNotWithOwnerError):
        await delete_item(item, ports=item_ports)
    with pytest.raises(ItemNotWithOwnerError):
        await set_item_group(item, None, ports=item_ports)


async def test_item_deleted_in_the_meantime(
    lucia: User, workshop: Group, fakes: Fakes, item_ports: ItemPorts
) -> None:
    item = await add_item(fakes.items, lucia, group=workshop)
    await fakes.items.delete(item.id, NOW)

    with pytest.raises(ItemNotFoundError):
        await set_item_group(item, None, ports=item_ports)
