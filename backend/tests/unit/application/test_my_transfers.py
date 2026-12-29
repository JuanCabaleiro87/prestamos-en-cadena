"""Casos de uso: los traspasos en curso de un usuario y quién ve cada pedido."""

from datetime import timedelta
from uuid import uuid4

import pytest

from prestamos.application.transfers import (
    TransferPorts,
    cancel_transfer,
    get_involved_transfer,
    list_my_transfers,
    request_item,
)
from prestamos.domain.transfers import TransferNotFoundError
from tests.fakes import Fakes, add_item, add_user, lend_item
from tests.unit.application.conftest import Circle


async def test_each_participant_sees_the_transfer(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = lend_item(
        fakes.items.db, await add_item(fakes.items, circle.lucia, group=circle.group), circle.mati
    )
    transfer = await request_item(item.id, circle.ana, ports=transfer_ports)

    for user in (circle.lucia, circle.mati, circle.ana):
        [view] = await list_my_transfers(user, transfers=fakes.transfers)
        assert view.transfer == transfer
        assert view.item_name == item.name
        assert (view.requester_username, view.holder_username, view.owner_username) == (
            "ana",
            "mati",
            "lucia",
        )


async def test_only_active_transfers_newest_first(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    older, newer, cancelled = [
        await add_item(fakes.items, circle.lucia, name=name, group=circle.group)
        for name in ("Catán", "Dixit", "Uno")
    ]
    await request_item(older.id, circle.mati, ports=transfer_ports)
    fakes.clock.advance(timedelta(minutes=5))
    await request_item(newer.id, circle.mati, ports=transfer_ports)
    dropped = await request_item(cancelled.id, circle.mati, ports=transfer_ports)
    await cancel_transfer(dropped, circle.mati, ports=transfer_ports)

    views = await list_my_transfers(circle.mati, transfers=fakes.transfers)

    assert [view.item_name for view in views] == ["Dixit", "Catán"]


async def test_participant_gets_the_transfer(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await add_item(fakes.items, circle.lucia, group=circle.group)
    transfer = await request_item(item.id, circle.mati, ports=transfer_ports)

    found = await get_involved_transfer(transfer.id, circle.mati, transfers=fakes.transfers)

    assert found == transfer


async def test_outsiders_and_the_admin_do_not_see_the_transfer(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    """lucia administra el grupo, pero el pedido es entre mati y ana."""
    item = await add_item(fakes.items, circle.mati, group=circle.group)
    transfer = await request_item(item.id, circle.ana, ports=transfer_ports)
    stranger = await add_user(fakes.users, "extranjero")

    for user in (circle.lucia, stranger):
        with pytest.raises(TransferNotFoundError):
            await get_involved_transfer(transfer.id, user, transfers=fakes.transfers)
    with pytest.raises(TransferNotFoundError):
        await get_involved_transfer(uuid4(), circle.mati, transfers=fakes.transfers)
