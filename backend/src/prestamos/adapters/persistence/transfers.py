"""Repositorio de los pedidos con SQLAlchemy."""

from uuid import UUID

from sqlalchemy import ColumnElement, Select, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from prestamos.adapters.persistence.models import ItemRecord, TransferRecord, UserRecord
from prestamos.domain.transfers import Transfer, TransferKind, TransferStatus
from prestamos.ports.transfers import TransferView

_ACTIVE = [status.value for status in TransferStatus if status.is_active]


class SqlAlchemyTransferRepository:
    """Implementa el puerto `TransferRepository` sobre la sesión del request."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, transfer: Transfer) -> None:
        self._session.add(
            TransferRecord(
                id=transfer.id,
                item_id=transfer.item_id,
                requester_id=transfer.requester_id,
                holder_id=transfer.holder_id,
                owner_id=transfer.owner_id,
                needs_owner_approval=transfer.needs_owner_approval,
                status=transfer.status,
                created_at=transfer.created_at,
                holder_approved_at=transfer.holder_approved_at,
                owner_approved_at=transfer.owner_approved_at,
                kind=transfer.kind,
            )
        )
        await self._session.flush()

    async def update(self, transfer: Transfer) -> None:
        record = await self._session.get_one(TransferRecord, transfer.id)
        record.status = transfer.status
        record.holder_approved_at = transfer.holder_approved_at
        record.owner_approved_at = transfer.owner_approved_at
        record.closed_at = transfer.closed_at
        record.closed_by = transfer.closed_by
        await self._session.flush()

    async def get(self, transfer_id: UUID) -> Transfer | None:
        record = await self._session.get(TransferRecord, transfer_id)
        return _to_domain(record) if record else None

    async def get_for_update(self, transfer_id: UUID) -> Transfer | None:
        record = await self._session.scalar(
            select(TransferRecord)
            .where(TransferRecord.id == transfer_id)
            # Se bloquea después del objeto, siempre en ese orden (ADR 0006).
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return _to_domain(record) if record else None

    async def get_active_for_item_for_update(self, item_id: UUID) -> Transfer | None:
        record = await self._session.scalar(
            select(TransferRecord)
            .where(TransferRecord.item_id == item_id, TransferRecord.status.in_(_ACTIVE))
            # Como mucho hay uno (índice único parcial), y se bloquea después del objeto.
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return _to_domain(record) if record else None

    async def get_view(self, transfer_id: UUID) -> TransferView | None:
        views = await self._views(TransferRecord.id == transfer_id)
        return views[0] if views else None

    async def list_active_for(self, user_id: UUID) -> list[TransferView]:
        return await self._views(
            TransferRecord.status.in_(_ACTIVE),
            or_(
                TransferRecord.requester_id == user_id,
                TransferRecord.holder_id == user_id,
                TransferRecord.owner_id == user_id,
            ),
        )

    async def _views(self, *conditions: ColumnElement[bool]) -> list[TransferView]:
        rows = await self._session.execute(_views_query().where(*conditions))
        return [
            TransferView(
                transfer=_to_domain(record),
                item_name=item_name,
                requester_username=requester,
                holder_username=holder,
                owner_username=owner,
            )
            for record, item_name, requester, holder, owner in rows
        ]


def _views_query() -> Select[TransferRecord, str, str, str, str]:
    """Los pedidos con el nombre del objeto y de las tres personas, del más nuevo al más viejo."""
    requester, holder, owner = aliased(UserRecord), aliased(UserRecord), aliased(UserRecord)
    return (
        select(TransferRecord, ItemRecord.name, requester.username, holder.username, owner.username)
        .join(ItemRecord, ItemRecord.id == TransferRecord.item_id)
        .join(requester, requester.id == TransferRecord.requester_id)
        .join(holder, holder.id == TransferRecord.holder_id)
        .join(owner, owner.id == TransferRecord.owner_id)
        .order_by(TransferRecord.created_at.desc(), TransferRecord.id.desc())
    )


def _to_domain(record: TransferRecord) -> Transfer:
    return Transfer(
        id=record.id,
        item_id=record.item_id,
        requester_id=record.requester_id,
        holder_id=record.holder_id,
        owner_id=record.owner_id,
        needs_owner_approval=record.needs_owner_approval,
        status=TransferStatus(record.status),
        created_at=record.created_at,
        holder_approved_at=record.holder_approved_at,
        owner_approved_at=record.owner_approved_at,
        closed_at=record.closed_at,
        closed_by=record.closed_by,
        kind=TransferKind(record.kind),
    )
