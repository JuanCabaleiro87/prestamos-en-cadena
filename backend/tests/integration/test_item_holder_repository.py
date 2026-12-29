"""El repositorio de objetos: quién lo tiene sale de la cadena (RN-28) y los eliminados
no existen (borrado lógico)."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.items import SqlAlchemyItemRepository
from prestamos.adapters.persistence.models import CustodyEventRecord, ItemRecord
from tests.fakes import NOW
from tests.integration.persistence_helpers import add_event, add_group, add_item, add_user


async def test_without_events_the_owner_holds_it(session: AsyncSession) -> None:
    lucia = await add_user(session, "lucia")
    item = await add_item(session, lucia)

    found = await SqlAlchemyItemRepository(session).get(item.id)

    assert found is not None
    assert found.holder_id == lucia.id


async def test_the_last_event_says_who_holds_it(session: AsyncSession) -> None:
    lucia, mati, ana = [await add_user(session, name) for name in ("lucia", "mati", "ana")]
    group = await add_group(session, "Juegos", lucia)
    item = await add_item(session, lucia, group=group)
    await add_event(session, item, lucia, mati)
    await add_event(session, item, mati, ana)
    items = SqlAlchemyItemRepository(session)

    found = await items.get(item.id)
    locked = await items.get_for_update(item.id)
    view = await items.get_view(item.id)
    [listed] = await items.list_for_group(group.id)

    assert found is not None
    assert locked is not None
    assert view is not None
    assert {found.holder_id, locked.holder_id, view.item.holder_id} == {ana.id}
    assert (view.owner_username, view.holder_username) == ("lucia", "ana")
    assert listed.holder_username == "ana"


async def test_events_are_ordered_by_time(session: AsyncSession) -> None:
    """Aunque se guarden en otro orden, manda la hora de la confirmación."""
    lucia, mati, ana = [await add_user(session, name) for name in ("lucia", "mati", "ana")]
    item = await add_item(session, lucia)
    await add_event(session, item, mati, ana, NOW + timedelta(hours=1))
    await add_event(session, item, lucia, mati, NOW)

    found = await SqlAlchemyItemRepository(session).get(item.id)

    assert found is not None
    assert found.holder_id == ana.id


async def test_deleted_items_do_not_exist(session: AsyncSession) -> None:
    lucia = await add_user(session, "lucia")
    group = await add_group(session, "Juegos", lucia)
    item = await add_item(session, lucia, group=group)
    items = SqlAlchemyItemRepository(session)

    await items.delete(item.id, NOW)

    assert await items.get(item.id) is None
    assert await items.get_for_update(item.id) is None
    assert await items.get_view(item.id) is None
    assert await items.list_for_owner(lucia.id) == []
    assert await items.list_for_group(group.id) == []
    record = await session.get_one(ItemRecord, item.id, populate_existing=True)
    assert record.deleted_at == NOW


async def test_deleting_keeps_the_custody_chain(session: AsyncSession) -> None:
    lucia, mati = await add_user(session, "lucia"), await add_user(session, "mati")
    item = await add_item(session, lucia)
    event_id = await add_event(session, item, lucia, mati)

    await SqlAlchemyItemRepository(session).delete(item.id, NOW)

    assert await session.get(CustodyEventRecord, event_id) is not None
