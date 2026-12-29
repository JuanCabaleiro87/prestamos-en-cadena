"""Lo que garantiza la base: la cadena de custodia es inmutable (RN-28) y un objeto
tiene como mucho un pedido en curso (RN-19a)."""

from uuid import UUID, uuid7

import pytest
from sqlalchemy import delete, update
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.models import CustodyEventRecord, TransferRecord
from prestamos.domain.items import Item
from prestamos.domain.transfers import TransferStatus
from prestamos.domain.users import User
from tests.fakes import NOW
from tests.integration.persistence_helpers import add_item, add_user


def transfer_record(item: Item, requester: User, status: TransferStatus) -> TransferRecord:
    return TransferRecord(
        id=uuid7(),
        item_id=item.id,
        requester_id=requester.id,
        holder_id=item.owner_id,
        owner_id=item.owner_id,
        needs_owner_approval=False,
        status=status,
        created_at=NOW,
    )


async def add_event(session: AsyncSession, item: Item, to: User) -> UUID:
    transfer = transfer_record(item, to, TransferStatus.COMPLETED)
    session.add(transfer)
    await session.flush()
    event = CustodyEventRecord(
        id=uuid7(),
        item_id=item.id,
        transfer_id=transfer.id,
        from_user_id=item.owner_id,
        to_user_id=to.id,
        occurred_at=NOW,
    )
    session.add(event)
    await session.flush()
    return event.id


async def test_custody_events_cannot_be_updated_or_deleted(session: AsyncSession) -> None:
    lucia, mati = await add_user(session, "lucia"), await add_user(session, "mati")
    event_id = await add_event(session, await add_item(session, lucia), mati)

    for statement in (
        update(CustodyEventRecord)
        .where(CustodyEventRecord.id == event_id)
        .values(to_user_id=lucia.id),
        delete(CustodyEventRecord).where(CustodyEventRecord.id == event_id),
    ):
        with pytest.raises(DBAPIError, match="inmutable"):
            async with session.begin_nested():
                await session.execute(statement)

    assert await session.get(CustodyEventRecord, event_id, populate_existing=True) is not None


async def test_only_one_active_transfer_per_item(session: AsyncSession) -> None:
    lucia, mati, ana = [await add_user(session, name) for name in ("lucia", "mati", "ana")]
    item = await add_item(session, lucia)
    session.add(transfer_record(item, mati, TransferStatus.PENDING))
    await session.flush()

    with pytest.raises(IntegrityError, match="uq_transfers_active"):
        async with session.begin_nested():
            session.add(transfer_record(item, ana, TransferStatus.APPROVED))
            await session.flush()


async def test_finished_transfers_do_not_count(session: AsyncSession) -> None:
    lucia, mati = await add_user(session, "lucia"), await add_user(session, "mati")
    item = await add_item(session, lucia)

    for status in (TransferStatus.CANCELLED, TransferStatus.REJECTED, TransferStatus.PENDING):
        session.add(transfer_record(item, mati, status))
        await session.flush()
