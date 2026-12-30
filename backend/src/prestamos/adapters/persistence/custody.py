"""Repositorio de la cadena de custodia con SQLAlchemy."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.models import CustodyEventRecord, UserRecord
from prestamos.domain.custody import CustodyEvent
from prestamos.ports.custody import CustodyEntry


class SqlAlchemyCustodyRepository:
    """Implementa el puerto `CustodyRepository`: agrega y lee (el trigger impide el resto)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, event: CustodyEvent) -> None:
        self._session.add(
            CustodyEventRecord(
                id=event.id,
                item_id=event.item_id,
                transfer_id=event.transfer_id,
                from_user_id=event.from_user_id,
                to_user_id=event.to_user_id,
                occurred_at=event.occurred_at,
            )
        )
        await self._session.flush()

    async def list_for_item(self, item_id: UUID) -> list[CustodyEntry]:
        rows = await self._session.execute(
            select(CustodyEventRecord, UserRecord.username)
            .join(UserRecord, UserRecord.id == CustodyEventRecord.to_user_id)
            .where(CustodyEventRecord.item_id == item_id)
            # El mismo orden que usa `holder_id_column()` para decidir el último.
            .order_by(CustodyEventRecord.occurred_at, CustodyEventRecord.id)
        )
        return [
            CustodyEntry(
                event=CustodyEvent(
                    id=record.id,
                    item_id=record.item_id,
                    transfer_id=record.transfer_id,
                    from_user_id=record.from_user_id,
                    to_user_id=record.to_user_id,
                    occurred_at=record.occurred_at,
                ),
                to_username=username,
            )
            for record, username in rows
        ]
