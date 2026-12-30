"""Leer la cadena en la base: los eventos de un objeto y desde cuándo lo tiene quien lo
tiene."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.custody import SqlAlchemyCustodyRepository
from prestamos.adapters.persistence.items import SqlAlchemyItemRepository
from tests.fakes import NOW
from tests.integration.persistence_helpers import add_event, add_group, add_item, add_user


async def test_events_of_an_item_in_order_with_names(session: AsyncSession) -> None:
    lucia, mati, ana = [await add_user(session, name) for name in ("lucia", "mati", "ana")]
    item = await add_item(session, lucia)
    other = await add_item(session, lucia, name="Dixit")
    # Se cargan desordenados: el repositorio los ordena por fecha.
    await add_event(session, item, mati, ana, occurred_at=NOW + timedelta(days=2))
    await add_event(session, item, lucia, mati, occurred_at=NOW + timedelta(days=1))
    await add_event(session, other, lucia, ana)

    entries = await SqlAlchemyCustodyRepository(session).list_for_item(item.id)

    assert [(e.event.to_user_id, e.to_username) for e in entries] == [
        (mati.id, "mati"),
        (ana.id, "ana"),
    ]
    assert [e.event.occurred_at for e in entries] == [
        NOW + timedelta(days=1),
        NOW + timedelta(days=2),
    ]


async def test_held_since_is_the_last_handover(session: AsyncSession) -> None:
    lucia, mati = await add_user(session, "lucia"), await add_user(session, "mati")
    group = await add_group(session, "Juegos", lucia)
    item = await add_item(session, lucia, group=group)
    untouched = await add_item(session, lucia, name="Dixit", group=group)
    await add_event(session, item, lucia, mati, occurred_at=NOW + timedelta(days=4))
    items = SqlAlchemyItemRepository(session)

    found, locked = await items.get(item.id), await items.get_for_update(item.id)
    views = {view.item.id: view.item for view in await items.list_for_group(group.id)}

    assert found is not None
    assert locked is not None
    assert found.held_since == locked.held_since == NOW + timedelta(days=4)
    assert views[item.id].held_since == NOW + timedelta(days=4)
    assert views[untouched.id].held_since == untouched.created_at
