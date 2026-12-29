"""Casos de uso: aprobar y rechazar un pedido (RN-19, RN-20, RN-20a)."""

import pytest

from prestamos.application.transfers import (
    TransferPorts,
    approve_transfer,
    reject_transfer,
    request_item,
)
from prestamos.domain.items import Item, ItemState
from prestamos.domain.transfers import NotTransferParticipantActionError, TransferStatus
from tests.fakes import Fakes, add_item, lend_item
from tests.unit.application.conftest import Circle


async def stored(fakes: Fakes, item: Item) -> Item:
    current = await fakes.items.get(item.id)
    assert current is not None
    return current


async def test_owner_approves_and_the_transfer_waits_for_delivery(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await add_item(fakes.items, circle.lucia, group=circle.group)
    transfer = await request_item(item.id, circle.mati, ports=transfer_ports)
    fakes.items.db.locks.clear()

    approved = await approve_transfer(transfer, circle.lucia, ports=transfer_ports)

    assert approved.status is TransferStatus.APPROVED
    assert await fakes.transfers.get(transfer.id) == approved
    assert (await stored(fakes, item)).state is ItemState.IN_TRANSFER
    assert fakes.items.db.locks == [("item", item.id), ("transfer", transfer.id)]


async def test_chain_transfer_needs_both_approvals(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = lend_item(
        fakes.items.db, await add_item(fakes.items, circle.lucia, group=circle.group), circle.mati
    )
    transfer = await request_item(item.id, circle.ana, ports=transfer_ports)

    halfway = await approve_transfer(transfer, circle.lucia, ports=transfer_ports)
    approved = await approve_transfer(transfer, circle.mati, ports=transfer_ports)

    assert halfway.status is TransferStatus.PENDING
    assert approved.status is TransferStatus.APPROVED


async def test_approval_uses_the_current_transfer(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    """Se aprueba sobre el pedido releído con el lock, no sobre el que llegó al caso de uso."""
    item = await add_item(fakes.items, circle.lucia, group=circle.group)
    transfer = await request_item(item.id, circle.mati, ports=transfer_ports)
    await approve_transfer(transfer, circle.lucia, ports=transfer_ports)

    with pytest.raises(NotTransferParticipantActionError):
        await approve_transfer(transfer, circle.mati, ports=transfer_ports)


async def test_rejection_returns_an_available_item(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await add_item(fakes.items, circle.lucia, group=circle.group)
    transfer = await request_item(item.id, circle.mati, ports=transfer_ports)

    rejected = await reject_transfer(transfer, circle.lucia, ports=transfer_ports)

    assert rejected.status is TransferStatus.REJECTED
    assert rejected.closed_by == circle.lucia.id
    assert (await stored(fakes, item)).state is ItemState.AVAILABLE


async def test_owner_rejection_keeps_the_item_with_its_holder(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = lend_item(
        fakes.items.db, await add_item(fakes.items, circle.lucia, group=circle.group), circle.mati
    )
    transfer = await request_item(item.id, circle.ana, ports=transfer_ports)

    await reject_transfer(transfer, circle.lucia, ports=transfer_ports)

    current = await stored(fakes, item)
    assert current.state is ItemState.LENT
    assert current.holder_id == circle.mati.id
