"""Lo que garantiza la base: la cadena de custodia es inmutable (RN-28) y un objeto
tiene como mucho un pedido en curso (RN-19a)."""

import pytest
from sqlalchemy import delete, update
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.models import CustodyEventRecord
from prestamos.domain.transfers import TransferStatus
from tests.integration.persistence_helpers import add_event, add_item, add_user, transfer_record


async def test_custody_events_cannot_be_updated_or_deleted(session: AsyncSession) -> None:
    lucia, mati = await add_user(session, "lucia"), await add_user(session, "mati")
    event_id = await add_event(session, await add_item(session, lucia), lucia, mati)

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
