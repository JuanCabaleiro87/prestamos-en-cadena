"""Objetos en juego de un miembro dentro de un grupo (RN-08), consultados en la base."""

from uuid import UUID

from sqlalchemy import and_, exists, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.items import holder_id_column
from prestamos.adapters.persistence.models import ItemRecord, TransferRecord
from prestamos.domain.items import ItemState
from prestamos.domain.transfers import TransferStatus

_ACTIVE = [status.value for status in TransferStatus if status.is_active]


class SqlAlchemyItemsInPlay:
    """Implementa el puerto `ItemsInPlay` con una sola consulta.

    Un miembro tiene objetos en juego en el grupo si tiene uno ajeno, si tiene uno propio
    que no está disponible (prestado o en traspaso), o si pidió uno y el pedido sigue en
    curso. Quien tiene el objeto o es su dueño en un traspaso en curso ya cae en las dos
    primeras condiciones.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def has_items_in_play(self, group_id: UUID, user_id: UUID) -> bool:
        in_group = and_(ItemRecord.group_id == group_id, ItemRecord.deleted_at.is_(None))
        holding_or_away = exists().where(
            in_group,
            or_(
                and_(ItemRecord.owner_id != user_id, holder_id_column() == user_id),
                and_(ItemRecord.owner_id == user_id, ItemRecord.state != ItemState.AVAILABLE),
            ),
        )
        requesting = exists().where(
            in_group,
            TransferRecord.item_id == ItemRecord.id,
            TransferRecord.requester_id == user_id,
            TransferRecord.status.in_(_ACTIVE),
        )
        return bool(await self._session.scalar(select(or_(holding_or_away, requesting))))
