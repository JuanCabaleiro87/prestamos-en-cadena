"""Repositorio de la cadena de custodia con SQLAlchemy."""

from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.models import CustodyEventRecord
from prestamos.domain.custody import CustodyEvent


class SqlAlchemyCustodyRepository:
    """Implementa el puerto `CustodyRepository`: solo agrega (el trigger impide el resto)."""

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
