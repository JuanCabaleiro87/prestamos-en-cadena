"""Repositorios de categorías y objetos con SQLAlchemy."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import ColumnElement, Select, delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.models import (
    CategoryRecord,
    GroupRecord,
    ItemRecord,
    UserRecord,
)
from prestamos.domain.items import Category, Item, ItemState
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
        await self._session.flush()

    async def delete(self, item_id: UUID, now: datetime) -> None:
        await self._session.execute(delete(ItemRecord).where(ItemRecord.id == item_id))

    async def get(self, item_id: UUID) -> Item | None:
        record = await self._session.get(ItemRecord, item_id)
        return _to_domain(record) if record else None

    async def get_for_update(self, item_id: UUID) -> Item | None:
        record = await self._session.scalar(
            select(ItemRecord)
            .where(ItemRecord.id == item_id)
            # FOR UPDATE: la fila del objeto es el punto donde se ordenan las operaciones
            # simultáneas sobre él (ADR 0006). `populate_existing` relee la fila aunque la
            # sesión ya la tenga en memoria, así se ve lo que dejó la otra transacción.
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return _to_domain(record) if record else None

    async def lock_owned_in_group(self, group_id: UUID, owner_id: UUID) -> None:
        await self._session.execute(
            select(ItemRecord.id)
            .where(ItemRecord.group_id == group_id, ItemRecord.owner_id == owner_id)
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
            .where(ItemRecord.group_id == group_id, ItemRecord.owner_id == owner_id)
            .values(group_id=None)
        )

    async def _views(self, condition: ColumnElement[bool]) -> list[ItemView]:
        rows = await self._session.execute(_views_query().where(condition))
        return [
            ItemView(
                item=_to_domain(record),
                owner_username=owner_username,
                holder_username=owner_username,
                category_name=category_name,
                group_name=group_name,
            )
            for record, owner_username, category_name, group_name in rows
        ]


def _views_query() -> Select[ItemRecord, str, str, str]:
    """Los objetos con los nombres de su dueño, su categoría y su grupo, por nombre.

    El grupo va con un outer join porque es opcional (S-04): para un objeto sin grupo, su
    nombre llega como `None`, aunque SQLAlchemy lo tipa como `str` (la columna no admite
    nulos). `ItemView.group_name` lo declara opcional.
    """
    return (
        select(ItemRecord, UserRecord.username, CategoryRecord.name, GroupRecord.name)
        .join(UserRecord, UserRecord.id == ItemRecord.owner_id)
        .join(CategoryRecord, CategoryRecord.slug == ItemRecord.category)
        .outerjoin(GroupRecord, GroupRecord.id == ItemRecord.group_id)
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
    )


def _to_domain(record: ItemRecord) -> Item:
    return Item(
        id=record.id,
        owner_id=record.owner_id,
        holder_id=record.owner_id,  # hasta que la cadena de custodia exista en la base
        group_id=record.group_id,
        name=record.name,
        description=record.description,
        category=record.category,
        image_url=record.image_url,
        requires_approval=record.requires_approval,
        state=ItemState(record.state),
        created_at=record.created_at,
    )
