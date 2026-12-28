"""Caso de uso: editar los datos de un objeto (RN-09, RN-12)."""

from dataclasses import replace

import pytest

from prestamos.application.items import ItemChanges, ItemPorts, edit_item
from prestamos.domain.items import (
    InvalidItemNameError,
    Item,
    ItemState,
    UnknownCategoryError,
)
from prestamos.domain.users import User
from tests.fakes import Fakes, add_item, add_user


@pytest.fixture
async def drill(fakes: Fakes) -> Item:
    lucia: User = await add_user(fakes.users, "lucia")
    item = replace(
        await add_item(fakes.items, lucia),
        description="Con mecha",
        image_url="https://example.com/a.jpg",
    )
    await fakes.items.update(item)
    return item


async def test_only_the_sent_fields_change(drill: Item, item_ports: ItemPorts) -> None:
    edited = await edit_item(
        drill, ItemChanges(name="  Taladro inalámbrico ", requires_approval=False), ports=item_ports
    )

    assert edited == replace(drill, name="Taladro inalámbrico", requires_approval=False)
    assert await item_ports.items.get(drill.id) == edited


async def test_every_field_can_change(drill: Item, item_ports: ItemPorts) -> None:
    changes = ItemChanges(
        name="Rayuela",
        description=" Primera edición ",
        category="libros",
        image_url="https://example.com/rayuela.jpg",
        requires_approval=False,
    )

    edited = await edit_item(drill, changes, ports=item_ports)

    assert (edited.name, edited.description, edited.category, edited.image_url) == (
        "Rayuela",
        "Primera edición",
        "libros",
        "https://example.com/rayuela.jpg",
    )
    assert edited.requires_approval is False


async def test_empty_strings_clear_description_and_image(
    drill: Item, item_ports: ItemPorts
) -> None:
    edited = await edit_item(drill, ItemChanges(description="", image_url=""), ports=item_ports)

    assert (edited.description, edited.image_url) == (None, None)


async def test_data_can_be_edited_in_any_state(drill: Item, item_ports: ItemPorts) -> None:
    lent = replace(drill, state=ItemState.LENT)

    edited = await edit_item(lent, ItemChanges(name="Taladro viajero"), ports=item_ports)

    assert edited.name == "Taladro viajero"
    assert edited.state is ItemState.LENT


@pytest.mark.parametrize(
    ("changes", "error"),
    [
        (ItemChanges(name="a"), InvalidItemNameError),
        (ItemChanges(category="naves"), UnknownCategoryError),
    ],
)
async def test_invalid_changes_leave_the_item_as_it_was(
    changes: ItemChanges, error: type[Exception], drill: Item, item_ports: ItemPorts
) -> None:
    with pytest.raises(error):
        await edit_item(drill, changes, ports=item_ports)

    assert await item_ports.items.get(drill.id) == drill
