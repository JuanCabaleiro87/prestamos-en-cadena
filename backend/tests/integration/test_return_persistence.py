"""Reclamos y devoluciones en la base: el tipo de traspaso, la marca de reclamado y si el
objeto está volviendo a su dueño."""

from dataclasses import replace
from uuid import uuid7

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.items import SqlAlchemyItemRepository
from prestamos.adapters.persistence.transfers import SqlAlchemyTransferRepository
from prestamos.domain.items import Item, ItemState
from prestamos.domain.transfers import Transfer, TransferKind, TransferStatus
from prestamos.domain.users import User
from tests.fakes import NOW
from tests.integration.persistence_helpers import (
    add_event,
    add_group,
    add_item,
    add_user,
    transfer_record,
)


def a_return(item: Item, holder: User) -> Transfer:
    return Transfer(
        id=uuid7(),
        item_id=item.id,
        requester_id=item.owner_id,
        holder_id=holder.id,
        owner_id=item.owner_id,
        needs_owner_approval=False,
        status=TransferStatus.APPROVED,
        created_at=NOW,
        holder_approved_at=NOW,
        kind=TransferKind.RETURN,
    )


async def test_a_return_must_go_to_the_owner(session: AsyncSession) -> None:
    lucia, mati = await add_user(session, "lucia"), await add_user(session, "mati")
    record = transfer_record(await add_item(session, lucia), mati, TransferStatus.APPROVED)
    record.kind = TransferKind.RETURN

    with pytest.raises(IntegrityError, match="ck_transfers_return_to_owner"):
        async with session.begin_nested():
            session.add(record)
            await session.flush()


async def test_kind_is_saved_and_read(session: AsyncSession) -> None:
    lucia, mati = await add_user(session, "lucia"), await add_user(session, "mati")
    item = await add_item(session, lucia)
    await add_event(session, item, lucia, mati)
    transfers = SqlAlchemyTransferRepository(session)
    returning = a_return(item, mati)

    await transfers.add(returning)

    assert await transfers.get(returning.id) == returning


async def test_reclaimed_at_is_saved_and_cleared(session: AsyncSession) -> None:
    lucia = await add_user(session, "lucia")
    items = SqlAlchemyItemRepository(session)
    item = await add_item(session, lucia)

    await items.update(replace(item, reclaimed_at=NOW))
    found = await items.get_for_update(item.id)
    assert found is not None
    assert found.reclaimed_at == NOW

    await items.update(replace(found, reclaimed_at=None))
    cleared = await items.get_for_update(item.id)
    assert cleared is not None
    assert cleared.reclaimed is False


async def test_an_item_with_a_return_in_progress_is_returning(session: AsyncSession) -> None:
    lucia, mati = await add_user(session, "lucia"), await add_user(session, "mati")
    group = await add_group(session, "Juegos", lucia)
    item = await add_item(session, lucia, group=group)
    other = await add_item(session, lucia, group=group, name="Dixit")
    await add_event(session, item, lucia, mati)
    items = SqlAlchemyItemRepository(session)
    await items.update(replace(item, state=ItemState.IN_TRANSFER))
    await SqlAlchemyTransferRepository(session).add(a_return(item, mati))

    found, locked = await items.get(item.id), await items.get_for_update(item.id)
    views = {view.item.id: view.item for view in await items.list_for_group(group.id)}

    assert found is not None
    assert locked is not None
    assert (found.returning, locked.returning) == (True, True)
    assert (views[item.id].returning, views[other.id].returning) == (True, False)


async def test_a_request_in_progress_is_not_a_return(session: AsyncSession) -> None:
    lucia, mati = await add_user(session, "lucia"), await add_user(session, "mati")
    item = await add_item(session, lucia)
    session.add(transfer_record(item, mati, TransferStatus.PENDING))
    await session.flush()

    found = await SqlAlchemyItemRepository(session).get(item.id)

    assert found is not None
    assert found.returning is False


async def test_active_transfer_of_an_item(session: AsyncSession) -> None:
    lucia, mati = await add_user(session, "lucia"), await add_user(session, "mati")
    item = await add_item(session, lucia)
    transfers = SqlAlchemyTransferRepository(session)
    session.add(transfer_record(item, mati, TransferStatus.CANCELLED))
    await session.flush()
    assert await transfers.get_active_for_item_for_update(item.id) is None

    pending = transfer_record(item, mati, TransferStatus.PENDING)
    session.add(pending)
    await session.flush()

    active = await transfers.get_active_for_item_for_update(item.id)
    assert active is not None
    assert (active.id, active.kind) == (pending.id, TransferKind.REQUEST)
