"""Casos de uso: reclamar y devolver un objeto (RN-24 a RN-26)."""

from datetime import timedelta

import pytest

from prestamos.application.transfers import (
    TransferPorts,
    approve_transfer,
    cancel_transfer,
    confirm_transfer,
    reclaim_item,
    request_item,
    return_item_to_owner,
)
from prestamos.domain.items import Item, ItemNotFoundError, ItemState
from prestamos.domain.transfers import TransferKind, TransferStatus
from tests.fakes import NOW, Fakes, add_item, lend_item
from tests.unit.application.conftest import Circle


async def stored(fakes: Fakes, item: Item) -> Item:
    current = await fakes.items.get(item.id)
    assert current is not None
    return current


async def lent_to_mati(circle: Circle, fakes: Fakes) -> Item:
    item = await add_item(fakes.items, circle.lucia, group=circle.group)
    return lend_item(fakes.items.db, item, circle.mati)


async def test_reclaim_marks_the_item(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await lent_to_mati(circle, fakes)

    reclaimed = await reclaim_item(item, circle.lucia, ports=transfer_ports)

    assert reclaimed.reclaimed_at == NOW
    current = await stored(fakes, item)
    assert (current.state, current.holder_id, current.reclaimed) == (
        ItemState.LENT,
        circle.mati.id,
        True,
    )


async def test_reclaim_cancels_the_request_and_locks_item_first(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await lent_to_mati(circle, fakes)
    transfer = await request_item(item.id, circle.ana, ports=transfer_ports)
    fakes.items.db.locks.clear()

    await reclaim_item(item, circle.lucia, ports=transfer_ports)

    assert fakes.items.db.locks == [("item", item.id), ("active_transfer", item.id)]
    cancelled = await fakes.transfers.get(transfer.id)
    assert cancelled is not None
    assert (cancelled.status, cancelled.closed_by) == (TransferStatus.CANCELLED, circle.lucia.id)
    assert (await stored(fakes, item)).state is ItemState.LENT


async def test_return_cancels_the_request_and_starts_the_return(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await lent_to_mati(circle, fakes)
    request = await request_item(item.id, circle.ana, ports=transfer_ports)
    fakes.items.db.locks.clear()

    returning = await return_item_to_owner(item, circle.mati, ports=transfer_ports)

    assert fakes.items.db.locks == [("item", item.id), ("active_transfer", item.id)]
    assert returning.kind is TransferKind.RETURN
    assert returning.requester_id == circle.lucia.id
    cancelled = await fakes.transfers.get(request.id)
    assert cancelled is not None
    assert cancelled.status is TransferStatus.CANCELLED
    current = await stored(fakes, item)
    assert (current.state, current.returning) == (ItemState.IN_TRANSFER, True)


async def test_confirmed_return_leaves_it_available_with_the_owner(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await lent_to_mati(circle, fakes)
    await reclaim_item(item, circle.lucia, ports=transfer_ports)
    returning = await return_item_to_owner(item, circle.mati, ports=transfer_ports)
    fakes.clock.advance(timedelta(hours=1))

    await confirm_transfer(returning, circle.lucia, ports=transfer_ports)

    current = await stored(fakes, item)
    assert (current.state, current.holder_id) == (ItemState.AVAILABLE, circle.lucia.id)
    assert (current.reclaimed, current.returning) == (False, False)
    event = fakes.items.db.custody[-1]
    assert (event.from_user_id, event.to_user_id) == (circle.mati.id, circle.lucia.id)
    assert event.occurred_at == NOW + timedelta(hours=1)


async def test_cancelled_return_leaves_it_lent_and_reclaimed(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await lent_to_mati(circle, fakes)
    await reclaim_item(item, circle.lucia, ports=transfer_ports)
    returning = await return_item_to_owner(item, circle.mati, ports=transfer_ports)

    await cancel_transfer(returning, circle.mati, ports=transfer_ports)

    current = await stored(fakes, item)
    assert (current.state, current.holder_id) == (ItemState.LENT, circle.mati.id)
    assert (current.reclaimed, current.returning) == (True, False)


async def test_return_after_an_approved_chain_request(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await lent_to_mati(circle, fakes)
    request = await request_item(item.id, circle.ana, ports=transfer_ports)
    for approver in (circle.mati, circle.lucia):
        await approve_transfer(request, approver, ports=transfer_ports)

    returning = await return_item_to_owner(item, circle.mati, ports=transfer_ports)

    assert returning.holder_id == circle.mati.id


async def test_deleted_item_cannot_be_reclaimed(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await lent_to_mati(circle, fakes)
    fakes.items.db.deleted_items.add(item.id)

    with pytest.raises(ItemNotFoundError):
        await reclaim_item(item, circle.lucia, ports=transfer_ports)
