"""Casos de uso: mis objetos y los objetos de un grupo (RN-16, S-04)."""

import pytest

from prestamos.application.groups import create_group
from prestamos.application.items import list_group_items, list_my_items
from prestamos.domain.groups import Group, Membership
from prestamos.domain.users import User
from tests.fakes import NOW, Fakes, add_item, add_user


@pytest.fixture
async def mati(fakes: Fakes) -> User:
    return await add_user(fakes.users, "mati")


@pytest.fixture
async def lucia(fakes: Fakes) -> User:
    return await add_user(fakes.users, "lucia")


@pytest.fixture
async def workshop(mati: User, lucia: User, fakes: Fakes) -> Group:
    group = await create_group("Taller", None, mati, groups=fakes.groups, clock=fakes.clock)
    await fakes.groups.add_member(Membership(group_id=group.id, user_id=lucia.id, joined_at=NOW))
    return group


async def test_my_items_by_name_with_their_group(
    workshop: Group, mati: User, lucia: User, fakes: Fakes
) -> None:
    saw = await add_item(fakes.items, lucia, name="Sierra", group=workshop)
    book = await add_item(fakes.items, lucia, name="Rayuela", category="libros")
    await add_item(fakes.items, mati, name="Martillo", group=workshop)

    views = await list_my_items(lucia, items=fakes.items)

    assert [view.item for view in views] == [book, saw]
    assert [view.group_name for view in views] == [None, "Taller"]
    assert [view.category_name for view in views] == ["Libros", "Herramientas"]


async def test_no_items_yet(lucia: User, fakes: Fakes) -> None:
    assert await list_my_items(lucia, items=fakes.items) == []


async def test_group_items_of_every_member_by_name(
    workshop: Group, mati: User, lucia: User, fakes: Fakes
) -> None:
    saw = await add_item(fakes.items, lucia, name="Sierra", group=workshop)
    hammer = await add_item(fakes.items, mati, name="Martillo", group=workshop)

    views = await list_group_items(workshop, items=fakes.items)

    assert [view.item for view in views] == [hammer, saw]
    assert [view.owner_username for view in views] == ["mati", "lucia"]


async def test_group_items_leave_out_other_groups_and_items_without_group(
    workshop: Group, mati: User, lucia: User, fakes: Fakes
) -> None:
    other = await create_group("Otro", None, lucia, groups=fakes.groups, clock=fakes.clock)
    await add_item(fakes.items, lucia, name="Sin grupo")
    await add_item(fakes.items, lucia, name="En otro", group=other)

    assert await list_group_items(workshop, items=fakes.items) == []
