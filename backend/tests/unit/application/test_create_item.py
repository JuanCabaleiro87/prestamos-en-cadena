"""Casos de uso: las categorías y crear un objeto (RN-09, RN-10, RN-12, S-02, S-03)."""

from uuid import uuid4

import pytest

from prestamos.application.groups import create_group
from prestamos.application.items import ItemPorts, NewItem, create_item, list_categories
from prestamos.domain.groups import GroupNotFoundError
from prestamos.domain.items import (
    InvalidImageUrlError,
    InvalidItemNameError,
    ItemState,
    UnknownCategoryError,
)
from prestamos.domain.users import User
from tests.fakes import FAKE_CATEGORIES, NOW, Fakes, add_user

DRILL = NewItem(
    name="  Taladro percutor ",
    description="  Con mecha de 8 mm ",
    category="herramientas",
    image_url=" https://example.com/taladro.jpg ",
)


@pytest.fixture
async def mati(fakes: Fakes) -> User:
    return await add_user(fakes.users, "mati")


async def test_categories_in_order(item_ports: ItemPorts) -> None:
    assert await list_categories(categories=item_ports.categories) == list(FAKE_CATEGORIES)


async def test_new_item_is_available_with_its_owner(
    mati: User, fakes: Fakes, item_ports: ItemPorts
) -> None:
    item = await create_item(DRILL, mati, group_id=None, ports=item_ports)

    assert item.owner_id == mati.id
    assert item.name == "Taladro percutor"
    assert item.description == "Con mecha de 8 mm"
    assert item.category == "herramientas"
    assert item.image_url == "https://example.com/taladro.jpg"
    assert item.state is ItemState.AVAILABLE
    assert item.group_id is None
    assert item.created_at == NOW
    assert await fakes.items.get(item.id) == item


async def test_requires_approval_by_default(mati: User, item_ports: ItemPorts) -> None:
    item = await create_item(DRILL, mati, group_id=None, ports=item_ports)

    assert item.requires_approval is True


async def test_owner_can_skip_approval(mati: User, item_ports: ItemPorts) -> None:
    data = NewItem(name="Catán", description=None, category="otra", requires_approval=False)

    item = await create_item(data, mati, group_id=None, ports=item_ports)

    assert item.requires_approval is False


async def test_blank_description_and_image_are_none(mati: User, item_ports: ItemPorts) -> None:
    data = NewItem(name="Catán", description="   ", category="otra", image_url="")

    item = await create_item(data, mati, group_id=None, ports=item_ports)

    assert (item.description, item.image_url) == (None, None)


async def test_created_in_a_group_of_the_owner(
    mati: User, fakes: Fakes, item_ports: ItemPorts
) -> None:
    group = await create_group("Taller", None, mati, groups=fakes.groups, clock=fakes.clock)

    item = await create_item(DRILL, mati, group_id=group.id, ports=item_ports)

    assert item.group_id == group.id


async def test_group_of_others_is_not_found(
    mati: User, fakes: Fakes, item_ports: ItemPorts
) -> None:
    lucia = await add_user(fakes.users, "lucia")
    group = await create_group("De lucia", None, lucia, groups=fakes.groups, clock=fakes.clock)

    for group_id in (group.id, uuid4()):
        with pytest.raises(GroupNotFoundError):
            await create_item(DRILL, mati, group_id=group_id, ports=item_ports)

    assert fakes.items.db.items == {}


@pytest.mark.parametrize(
    ("data", "error"),
    [
        (NewItem(name="a", description=None, category="otra"), InvalidItemNameError),
        (NewItem(name="Catán", description=None, category="naves"), UnknownCategoryError),
        (
            NewItem(name="Catán", description=None, category="otra", image_url="ftp://x.com/a"),
            InvalidImageUrlError,
        ),
    ],
)
async def test_invalid_data_creates_nothing(
    data: NewItem, error: type[Exception], mati: User, fakes: Fakes, item_ports: ItemPorts
) -> None:
    with pytest.raises(error):
        await create_item(data, mati, group_id=None, ports=item_ports)

    assert fakes.items.db.items == {}
