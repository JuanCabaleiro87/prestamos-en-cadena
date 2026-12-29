"""Los repositorios de pedidos y de la cadena de custodia contra la base."""

from dataclasses import replace
from datetime import timedelta
from uuid import uuid4, uuid7

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.custody import SqlAlchemyCustodyRepository
from prestamos.adapters.persistence.models import CustodyEventRecord
from prestamos.adapters.persistence.transfers import SqlAlchemyTransferRepository
from prestamos.domain.custody import CustodyEvent
from prestamos.domain.items import Item
from prestamos.domain.transfers import Transfer, TransferStatus
from prestamos.domain.users import User
from tests.fakes import NOW
from tests.integration.persistence_helpers import add_item, add_user


def new_transfer(item: Item, requester: User, minutes: int = 0) -> Transfer:
    return Transfer(
        id=uuid7(),
        item_id=item.id,
        requester_id=requester.id,
        holder_id=item.holder_id,
        owner_id=item.owner_id,
        needs_owner_approval=False,
        status=TransferStatus.PENDING,
        created_at=NOW + timedelta(minutes=minutes),
    )


async def test_add_get_and_update(session: AsyncSession) -> None:
    lucia, mati = await add_user(session, "lucia"), await add_user(session, "mati")
    transfers = SqlAlchemyTransferRepository(session)
    transfer = new_transfer(await add_item(session, lucia), mati)

    await transfers.add(transfer)
    assert await transfers.get(transfer.id) == transfer
    assert await transfers.get(uuid4()) is None

    closed = replace(
        transfer,
        status=TransferStatus.CANCELLED,
        holder_approved_at=NOW,
        closed_at=NOW,
        closed_by=mati.id,
    )
    await transfers.update(closed)
    assert await transfers.get_for_update(transfer.id) == closed


async def test_view_has_the_names(session: AsyncSession) -> None:
    lucia, mati = await add_user(session, "lucia"), await add_user(session, "mati")
    transfers = SqlAlchemyTransferRepository(session)
    transfer = new_transfer(await add_item(session, lucia, "Catán"), mati)
    await transfers.add(transfer)

    view = await transfers.get_view(transfer.id)

    assert view is not None
    assert view.transfer == transfer
    assert (view.item_name, view.requester_username) == ("Catán", "mati")
    assert (view.holder_username, view.owner_username) == ("lucia", "lucia")
    assert await transfers.get_view(uuid4()) is None


async def test_active_transfers_of_a_participant_newest_first(session: AsyncSession) -> None:
    lucia, mati, ana = [await add_user(session, name) for name in ("lucia", "mati", "ana")]
    transfers = SqlAlchemyTransferRepository(session)
    older = new_transfer(await add_item(session, lucia, "Catán"), mati)
    newer = new_transfer(await add_item(session, lucia, "Dixit"), ana, minutes=5)
    closed = replace(
        new_transfer(await add_item(session, lucia, "Uno"), mati, minutes=9),
        status=TransferStatus.COMPLETED,
    )
    for transfer in (older, newer, closed):
        await transfers.add(transfer)

    assert [v.transfer for v in await transfers.list_active_for(lucia.id)] == [newer, older]
    assert [v.transfer for v in await transfers.list_active_for(mati.id)] == [older]
    assert await transfers.list_active_for(uuid4()) == []


async def test_custody_event_is_added(session: AsyncSession) -> None:
    lucia, mati = await add_user(session, "lucia"), await add_user(session, "mati")
    item = await add_item(session, lucia)
    transfer = new_transfer(item, mati)
    await SqlAlchemyTransferRepository(session).add(transfer)
    event = CustodyEvent(
        id=uuid7(),
        item_id=item.id,
        transfer_id=transfer.id,
        from_user_id=lucia.id,
        to_user_id=mati.id,
        occurred_at=NOW,
    )

    await SqlAlchemyCustodyRepository(session).add(event)

    record = await session.scalar(select(CustodyEventRecord))
    assert record is not None
    assert (record.from_user_id, record.to_user_id, record.transfer_id) == (
        lucia.id,
        mati.id,
        transfer.id,
    )
