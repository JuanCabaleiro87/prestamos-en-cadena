"""Casos de uso: confirmar la entrega y cancelar un traspaso (RN-21, RN-22, RN-23a)."""

from datetime import timedelta

from prestamos.application.transfers import (
    TransferPorts,
    approve_transfer,
    cancel_transfer,
    confirm_transfer,
    request_item,
)
from prestamos.domain.items import Item, ItemState
from prestamos.domain.transfers import TransferStatus
from tests.fakes import NOW, Fakes, add_item, lend_item
from tests.unit.application.conftest import Circle


async def stored(fakes: Fakes, item: Item) -> Item:
    current = await fakes.items.get(item.id)
    assert current is not None
    return current


async def test_confirmed_delivery_changes_hands(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await add_item(fakes.items, circle.lucia, group=circle.group)
    transfer = await request_item(item.id, circle.mati, ports=transfer_ports)
    await approve_transfer(transfer, circle.lucia, ports=transfer_ports)
    fakes.clock.advance(timedelta(hours=2))

    completed = await confirm_transfer(transfer, circle.mati, ports=transfer_ports)

    assert completed.status is TransferStatus.COMPLETED
    current = await stored(fakes, item)
    assert (current.state, current.holder_id) == (ItemState.LENT, circle.mati.id)
    [event] = fakes.items.db.custody
    assert (event.from_user_id, event.to_user_id) == (circle.lucia.id, circle.mati.id)
    assert (event.item_id, event.transfer_id) == (item.id, transfer.id)
    assert event.occurred_at == NOW + timedelta(hours=2)


async def test_chain_delivery_adds_a_second_event(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = lend_item(
        fakes.items.db, await add_item(fakes.items, circle.lucia, group=circle.group), circle.mati
    )
    transfer = await request_item(item.id, circle.ana, ports=transfer_ports)
    for approver in (circle.mati, circle.lucia):
        await approve_transfer(transfer, approver, ports=transfer_ports)

    await confirm_transfer(transfer, circle.ana, ports=transfer_ports)

    first, second = fakes.items.db.custody
    assert first.to_user_id == circle.mati.id
    assert (second.from_user_id, second.to_user_id) == (circle.mati.id, circle.ana.id)
    assert (await stored(fakes, item)).holder_id == circle.ana.id


async def test_cancel_a_pending_request(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await add_item(fakes.items, circle.lucia, group=circle.group)
    transfer = await request_item(item.id, circle.mati, ports=transfer_ports)

    cancelled = await cancel_transfer(transfer, circle.mati, ports=transfer_ports)

    assert cancelled.status is TransferStatus.CANCELLED
    assert cancelled.closed_by == circle.mati.id
    assert (await stored(fakes, item)).state is ItemState.AVAILABLE
    assert fakes.items.db.custody == []


async def test_cancel_an_approved_chain_transfer(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = lend_item(
        fakes.items.db, await add_item(fakes.items, circle.lucia, group=circle.group), circle.mati
    )
    transfer = await request_item(item.id, circle.ana, ports=transfer_ports)
    for approver in (circle.mati, circle.lucia):
        await approve_transfer(transfer, approver, ports=transfer_ports)

    await cancel_transfer(transfer, circle.lucia, ports=transfer_ports)

    current = await stored(fakes, item)
    assert (current.state, current.holder_id) == (ItemState.LENT, circle.mati.id)
    assert len(fakes.items.db.custody) == 1
