"""Caso de uso: la cadena de custodia que ve el dueño (RN-27, RN-29)."""

from datetime import timedelta

from prestamos.application.custody import view_custody_chain
from prestamos.application.transfers import TransferPorts, confirm_transfer, return_item_to_owner
from tests.fakes import NOW, Fakes, add_item, lend_item
from tests.unit.application.conftest import Circle


async def test_a_new_item_has_one_stretch_of_its_owner(circle: Circle, fakes: Fakes) -> None:
    item = await add_item(fakes.items, circle.lucia, group=circle.group)
    fakes.clock.advance(timedelta(days=3, hours=2))

    [stretch] = await view_custody_chain(
        item, custody=fakes.custody, items=fakes.items, clock=fakes.clock
    )

    assert (stretch.holder_id, stretch.holder_username) == (circle.lucia.id, "lucia")
    assert (stretch.since, stretch.until, stretch.days) == (NOW, None, 3)


async def test_chain_with_names_and_days(
    circle: Circle, fakes: Fakes, transfer_ports: TransferPorts
) -> None:
    item = await add_item(fakes.items, circle.lucia, group=circle.group)
    fakes.clock.advance(timedelta(days=2))
    lend_item(fakes.items.db, item, circle.mati, at=fakes.clock.now())
    fakes.clock.advance(timedelta(days=5))
    returning = await return_item_to_owner(item, circle.mati, ports=transfer_ports)
    await confirm_transfer(returning, circle.lucia, ports=transfer_ports)
    fakes.clock.advance(timedelta(hours=10))

    chain = await view_custody_chain(
        item, custody=fakes.custody, items=fakes.items, clock=fakes.clock
    )

    assert [(s.holder_username, s.days) for s in chain] == [("lucia", 0), ("mati", 5), ("lucia", 2)]
    assert chain[0].until is None
    assert chain[1].until == chain[0].since
