"""Casos de uso: quién ve un objeto y quién lo puede modificar (RN-05, RN-09, S-04)."""

from uuid import uuid4

import pytest

from prestamos.application.groups import create_group
from prestamos.application.items import get_owned_item, get_visible_item
from prestamos.domain.groups import Group, Membership
from prestamos.domain.items import ItemNotFoundError, NotItemOwnerError
from prestamos.domain.users import User
from tests.fakes import NOW, Fakes, add_item, add_user


@pytest.fixture
async def mati(fakes: Fakes) -> User:
    return await add_user(fakes.users, "mati")


@pytest.fixture
async def lucia(fakes: Fakes) -> User:
    return await add_user(fakes.users, "lucia")


@pytest.fixture
async def outsider(fakes: Fakes) -> User:
    return await add_user(fakes.users, "pablo")


@pytest.fixture
async def workshop(mati: User, lucia: User, fakes: Fakes) -> Group:
    """Grupo de mati (administrador), con lucia como miembro común."""
    group = await create_group("Taller", None, mati, groups=fakes.groups, clock=fakes.clock)
    await fakes.groups.add_member(Membership(group_id=group.id, user_id=lucia.id, joined_at=NOW))
    return group


async def test_owner_sees_and_owns_an_item_without_group(lucia: User, fakes: Fakes) -> None:
    item = await add_item(fakes.items, lucia)

    assert await get_visible_item(item.id, lucia, items=fakes.items, groups=fakes.groups) == item
    assert await get_owned_item(item.id, lucia, items=fakes.items, groups=fakes.groups) == item


async def test_member_of_the_group_sees_the_item(
    workshop: Group, mati: User, lucia: User, fakes: Fakes
) -> None:
    item = await add_item(fakes.items, lucia, group=workshop)

    assert await get_visible_item(item.id, mati, items=fakes.items, groups=fakes.groups) == item


async def test_admin_does_not_own_the_items_of_others(
    workshop: Group, mati: User, lucia: User, fakes: Fakes
) -> None:
    item = await add_item(fakes.items, lucia, group=workshop)

    with pytest.raises(NotItemOwnerError):
        await get_owned_item(item.id, mati, items=fakes.items, groups=fakes.groups)


async def test_outsider_does_not_see_an_item_of_a_group(
    workshop: Group, lucia: User, outsider: User, fakes: Fakes
) -> None:
    item = await add_item(fakes.items, lucia, group=workshop)

    with pytest.raises(ItemNotFoundError):
        await get_visible_item(item.id, outsider, items=fakes.items, groups=fakes.groups)
    with pytest.raises(ItemNotFoundError):
        await get_owned_item(item.id, outsider, items=fakes.items, groups=fakes.groups)


async def test_item_without_group_is_only_for_its_owner(
    workshop: Group, mati: User, lucia: User, fakes: Fakes
) -> None:
    item = await add_item(fakes.items, lucia)

    with pytest.raises(ItemNotFoundError):
        await get_visible_item(item.id, mati, items=fakes.items, groups=fakes.groups)


async def test_former_member_no_longer_sees_the_item(
    workshop: Group, mati: User, lucia: User, fakes: Fakes
) -> None:
    item = await add_item(fakes.items, mati, group=workshop)
    await fakes.groups.remove_member(workshop.id, lucia.id)

    with pytest.raises(ItemNotFoundError):
        await get_visible_item(item.id, lucia, items=fakes.items, groups=fakes.groups)


async def test_missing_item_is_not_found(lucia: User, fakes: Fakes) -> None:
    with pytest.raises(ItemNotFoundError):
        await get_visible_item(uuid4(), lucia, items=fakes.items, groups=fakes.groups)
