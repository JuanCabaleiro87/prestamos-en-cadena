"""Caso de uso: pedir un objeto (RN-17 a RN-19a, S-09)."""

from uuid import uuid4

import pytest

from prestamos.application.transfers import TransferPorts, request_item
from prestamos.domain.items import (
    AlreadyHoldingItemError,
    ItemAlreadyRequestedError,
    ItemNotFoundError,
    ItemState,
    OwnItemRequestError,
)
from prestamos.domain.transfers import TransferStatus
from tests.fakes import NOW, Fakes, add_item, add_user, lend_item
from tests.unit.application.conftest import Circle


async def test_request_an_available_item(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await add_item(fakes.items, circle.lucia, group=circle.group)

    transfer = await request_item(item.id, circle.mati, ports=transfer_ports)

    assert transfer.status is TransferStatus.PENDING
    assert (transfer.requester_id, transfer.holder_id) == (circle.mati.id, circle.lucia.id)
    assert transfer.created_at == NOW
    assert await fakes.transfers.get(transfer.id) == transfer
    stored = await fakes.items.get(item.id)
    assert stored is not None
    assert stored.state is ItemState.IN_TRANSFER
    assert stored.holder_id == circle.lucia.id


async def test_request_in_chain_goes_to_the_holder(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await add_item(fakes.items, circle.lucia, group=circle.group)
    lend_item(fakes.items.db, item, circle.mati)

    transfer = await request_item(item.id, circle.ana, ports=transfer_ports)

    assert transfer.holder_id == circle.mati.id
    assert transfer.needs_owner_approval is True
    stored = await fakes.items.get(item.id)
    assert stored is not None
    assert stored.holder_id == circle.mati.id


async def test_request_locks_the_item_and_the_membership(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await add_item(fakes.items, circle.lucia, group=circle.group)

    await request_item(item.id, circle.mati, ports=transfer_ports)

    assert fakes.items.db.locks == [("item", item.id), ("membership_for_share", circle.mati.id)]


async def test_item_of_a_group_you_are_not_in(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await add_item(fakes.items, circle.lucia, group=circle.group)
    stranger = await add_user(fakes.users, "extranjero")

    with pytest.raises(ItemNotFoundError):
        await request_item(item.id, stranger, ports=transfer_ports)


async def test_item_without_group(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await add_item(fakes.items, circle.lucia)

    with pytest.raises(ItemNotFoundError):
        await request_item(item.id, circle.mati, ports=transfer_ports)


async def test_missing_or_deleted_item(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await add_item(fakes.items, circle.lucia, group=circle.group)
    await fakes.items.delete(item.id, NOW)

    for item_id in (item.id, uuid4()):
        with pytest.raises(ItemNotFoundError):
            await request_item(item_id, circle.mati, ports=transfer_ports)


async def test_item_rules_apply(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    own = await add_item(fakes.items, circle.lucia, group=circle.group)
    held = lend_item(
        fakes.items.db, await add_item(fakes.items, circle.lucia, group=circle.group), circle.mati
    )
    requested = await add_item(fakes.items, circle.lucia, group=circle.group)
    await request_item(requested.id, circle.ana, ports=transfer_ports)

    with pytest.raises(OwnItemRequestError):
        await request_item(own.id, circle.lucia, ports=transfer_ports)
    with pytest.raises(AlreadyHoldingItemError):
        await request_item(held.id, circle.mati, ports=transfer_ports)
    with pytest.raises(ItemAlreadyRequestedError):
        await request_item(requested.id, circle.mati, ports=transfer_ports)
