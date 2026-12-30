"""Repositorios de categorías y objetos con SQLAlchemy."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import ColumnElement, Select, and_, exists, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from prestamos.adapters.persistence.models import (
    CategoryRecord,
    CustodyEventRecord,
    GroupRecord,
    ItemRecord,
    TransferRecord,
    UserRecord,
)
from prestamos.domain.items import Category, Item, ItemState
from prestamos.domain.transfers import TransferKind, TransferStatus
from prestamos.ports.items import ItemView


class SqlAlchemyCategoryRepository:
    """Implementa el puerto `CategoryRepository` sobre la sesión del request."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_all(self) -> list[Category]:
        records = await self._session.scalars(
            select(CategoryRecord).order_by(CategoryRecord.position)
        )
        return [Category(slug=record.slug, name=record.name) for record in records]

    async def get(self, slug: str) -> Category | None:
        record = await self._session.get(CategoryRecord, slug)
        return Category(slug=record.slug, name=record.name) if record else None


class SqlAlchemyItemRepository:
    """Implementa el puerto `ItemRepository` sobre la sesión del request."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, item: Item) -> None:
        self._session.add(_to_record(item))
        await self._session.flush()

    async def update(self, item: Item) -> None:
        record = await self._session.get_one(ItemRecord, item.id)
        record.group_id = item.group_id
        record.name = item.name
        record.description = item.description
        record.category = item.category
        record.image_url = item.image_url
        record.requires_approval = item.requires_approval
        record.state = item.state
        record.reclaimed_at = item.reclaimed_at
        await self._session.flush()

    async def delete(self, item_id: UUID, now: datetime) -> None:
        await self._session.execute(
            update(ItemRecord).where(ItemRecord.id == item_id).values(deleted_at=now)
        )

    async def get(self, item_id: UUID) -> Item | None:
        row = (await self._session.execute(_items_query().where(ItemRecord.id == item_id))).first()
        return _to_domain(*row) if row else None

    async def get_for_update(self, item_id: UUID) -> Item | None:
        row = (
            await self._session.execute(
                _items_query()
                .where(ItemRecord.id == item_id)
                # FOR UPDATE: la fila del objeto es el punto donde se ordenan las
                # operaciones simultáneas sobre él (ADR 0006). `populate_existing` relee
                # la fila aunque la sesión ya la tenga en memoria, así se ve lo que dejó
                # la otra transacción.
                .with_for_update(of=ItemRecord)
                .execution_options(populate_existing=True)
            )
        ).first()
        return _to_domain(*row) if row else None

    async def lock_owned_in_group(self, group_id: UUID, owner_id: UUID) -> None:
        await self._session.execute(
            select(ItemRecord.id)
            .where(
                ItemRecord.group_id == group_id,
                ItemRecord.owner_id == owner_id,
                ItemRecord.deleted_at.is_(None),
            )
            .with_for_update()
        )

    async def get_view(self, item_id: UUID) -> ItemView | None:
        views = await self._views(ItemRecord.id == item_id)
        return views[0] if views else None

    async def list_for_owner(self, owner_id: UUID) -> list[ItemView]:
        return await self._views(ItemRecord.owner_id == owner_id)

    async def list_for_group(self, group_id: UUID) -> list[ItemView]:
        return await self._views(ItemRecord.group_id == group_id)

    async def remove_from_group(self, group_id: UUID, owner_id: UUID) -> None:
        await self._session.execute(
            update(ItemRecord)
            .where(
                ItemRecord.group_id == group_id,
                ItemRecord.owner_id == owner_id,
                ItemRecord.deleted_at.is_(None),
            )
            .values(group_id=None)
        )

    async def _views(self, condition: ColumnElement[bool]) -> list[ItemView]:
        rows = await self._session.execute(_views_query().where(condition))
        return [
            ItemView(
                item=_to_domain(record, holder_id, returning, last_handover_at),
                owner_username=owner_name,
                holder_username=holder_name,
                category_name=category,
                group_name=group,
            )
            for (
                record,
                holder_id,
                returning,
                last_handover_at,
                owner_name,
                holder_name,
                category,
                group,
            ) in rows
        ]


def holder_id_column() -> ColumnElement[UUID]:
    """Quién tiene el objeto: quien lo recibió en el último evento de su cadena, o su
    dueño si la cadena está vacía (RN-28). Es una subconsulta correlacionada, que usa el
    índice `(item_id, occurred_at)`.
    """
    last_receiver = (
        select(CustodyEventRecord.to_user_id)
        .where(CustodyEventRecord.item_id == ItemRecord.id)
        .order_by(CustodyEventRecord.occurred_at.desc(), CustodyEventRecord.id.desc())
        .limit(1)
        .scalar_subquery()
    )
    return func.coalesce(last_receiver, ItemRecord.owner_id)


def last_handover_column() -> ColumnElement[datetime]:
    """La fecha del último evento de la cadena del objeto, o `NULL` si nunca cambió de
    mano: de ahí sale desde cuándo lo tiene quien lo tiene (RN-29). SQLAlchemy la tipa
    como `datetime`, aunque puede llegar `None`, como el nombre del grupo en las vistas."""
    return (
        select(func.max(CustodyEventRecord.occurred_at))
        .where(CustodyEventRecord.item_id == ItemRecord.id)
        .scalar_subquery()
    )


def returning_column() -> ColumnElement[bool]:
    """Si el traspaso en curso del objeto es una devolución (RN-25). Usa el índice único
    parcial de traspasos en curso por objeto."""
    return exists().where(
        and_(
            TransferRecord.item_id == ItemRecord.id,
            TransferRecord.status.in_([status for status in TransferStatus if status.is_active]),
            TransferRecord.kind == TransferKind.RETURN,
        )
    )


def _items_query() -> Select[ItemRecord, UUID, bool, datetime]:
    """Los objetos no eliminados, con quién los tiene, si están volviendo a su dueño y
    cuándo cambiaron de mano por última vez."""
    return select(ItemRecord, holder_id_column(), returning_column(), last_handover_column()).where(
        ItemRecord.deleted_at.is_(None)
    )


def _views_query() -> Select[ItemRecord, UUID, bool, datetime, str, str, str, str]:
    """Los objetos no eliminados con quién los tiene, si están volviendo a su dueño y los
    nombres de su dueño, de quien los tiene, de su categoría y de su grupo, por nombre.

    El grupo va con un outer join porque es opcional (S-04): para un objeto sin grupo, su
    nombre llega como `None`, aunque SQLAlchemy lo tipa como `str` (la columna no admite
    nulos). `ItemView.group_name` lo declara opcional.
    """
    holder_id = holder_id_column()
    owner, holder = aliased(UserRecord), aliased(UserRecord)
    return (
        select(
            ItemRecord,
            holder_id,
            returning_column(),
            last_handover_column(),
            owner.username,
            holder.username,
            CategoryRecord.name,
            GroupRecord.name,
        )
        .join(owner, owner.id == ItemRecord.owner_id)
        .join(holder, holder.id == holder_id)
        .join(CategoryRecord, CategoryRecord.slug == ItemRecord.category)
        .outerjoin(GroupRecord, GroupRecord.id == ItemRecord.group_id)
        .where(ItemRecord.deleted_at.is_(None))
        .order_by(ItemRecord.name, ItemRecord.id)
    )


def _to_record(item: Item) -> ItemRecord:
    return ItemRecord(
        id=item.id,
        owner_id=item.owner_id,
        group_id=item.group_id,
        name=item.name,
        description=item.description,
        category=item.category,
        image_url=item.image_url,
        requires_approval=item.requires_approval,
        state=item.state,
        created_at=item.created_at,
        reclaimed_at=item.reclaimed_at,
    )


def _to_domain(
    record: ItemRecord, holder_id: UUID, returning: bool, last_handover_at: datetime | None
) -> Item:
    return Item(
        id=record.id,
        owner_id=record.owner_id,
        holder_id=holder_id,
        group_id=record.group_id,
        name=record.name,
        description=record.description,
        category=record.category,
        image_url=record.image_url,
        requires_approval=record.requires_approval,
        state=ItemState(record.state),
        created_at=record.created_at,
        reclaimed_at=record.reclaimed_at,
        returning=returning,
        last_handover_at=last_handover_at,
    )
