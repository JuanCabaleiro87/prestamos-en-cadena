"""Repositorios de categorías y objetos contra la base real."""

from dataclasses import replace
from uuid import uuid4, uuid7

from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.groups import SqlAlchemyGroupRepository
from prestamos.adapters.persistence.items import (
    SqlAlchemyCategoryRepository,
    SqlAlchemyItemRepository,
)
from prestamos.domain.groups import Group
from prestamos.domain.items import Category, Item, ItemState
from prestamos.domain.users import User
from tests.fakes import NOW
from tests.integration.persistence_helpers import add_group, add_user


def new_item(owner: User, name: str, group: Group | None = None) -> Item:
    return Item(
        id=uuid7(),
        owner_id=owner.id,
        holder_id=owner.id,
        group_id=group.id if group else None,
        name=name,
        description="Con mecha de 8 mm",
        category="herramientas",
        image_url="https://example.com/taladro.jpg",
        requires_approval=True,
        state=ItemState.AVAILABLE,
        created_at=NOW,
    )


async def test_categories_in_order(session: AsyncSession) -> None:
    categories = await SqlAlchemyCategoryRepository(session).list_all()

    assert len(categories) == 12
    assert categories[0] == Category(slug="libros", name="Libros")
    assert categories[-1] == Category(slug="otra", name="Otra")


async def test_get_category_by_slug(session: AsyncSession) -> None:
    categories = SqlAlchemyCategoryRepository(session)

    assert await categories.get("herramientas") == Category(
        slug="herramientas", name="Herramientas"
    )
    assert await categories.get("naves") is None


async def test_add_get_update_and_delete(session: AsyncSession) -> None:
    lucia = await add_user(session, "lucia")
    items = SqlAlchemyItemRepository(session)
    drill = new_item(lucia, "Taladro")

    await items.add(drill)
    assert await items.get(drill.id) == drill

    edited = replace(drill, name="Taladro viajero", description=None, state=ItemState.LENT)
    await items.update(edited)
    assert await items.get(drill.id) == edited

    await items.delete(drill.id, NOW)
    assert await items.get(drill.id) is None
    assert await items.get(uuid4()) is None


async def test_view_has_owner_category_and_group_names(session: AsyncSession) -> None:
    lucia = await add_user(session, "lucia")
    workshop = await add_group(session, "Taller", lucia)
    items = SqlAlchemyItemRepository(session)
    drill = new_item(lucia, "Taladro", workshop)
    await items.add(drill)

    view = await items.get_view(drill.id)

    assert view is not None
    assert (view.item, view.owner_username, view.category_name, view.group_name) == (
        drill,
        "lucia",
        "Herramientas",
        "Taller",
    )
    assert await items.get_view(uuid4()) is None


async def test_list_for_owner_by_name(session: AsyncSession) -> None:
    lucia = await add_user(session, "lucia")
    mati = await add_user(session, "mati")
    workshop = await add_group(session, "Taller", lucia)
    items = SqlAlchemyItemRepository(session)
    saw = new_item(lucia, "Sierra", workshop)
    book = new_item(lucia, "Rayuela")
    for item in (saw, book, new_item(mati, "Martillo")):
        await items.add(item)

    views = await items.list_for_owner(lucia.id)

    assert [view.item for view in views] == [book, saw]
    assert [view.group_name for view in views] == [None, "Taller"]


async def test_list_for_group_by_name_with_owner(session: AsyncSession) -> None:
    lucia = await add_user(session, "lucia")
    mati = await add_user(session, "mati")
    workshop = await add_group(session, "Taller", lucia)
    other = await add_group(session, "Otro", mati)
    items = SqlAlchemyItemRepository(session)
    saw = new_item(lucia, "Sierra", workshop)
    hammer = new_item(mati, "Martillo", workshop)
    for item in (saw, hammer, new_item(mati, "En otro", other), new_item(lucia, "Sin grupo")):
        await items.add(item)

    views = await items.list_for_group(workshop.id)

    assert [view.item for view in views] == [hammer, saw]
    assert [view.owner_username for view in views] == ["mati", "lucia"]


async def test_remove_from_group_only_touches_that_owner_and_group(
    session: AsyncSession,
) -> None:
    lucia = await add_user(session, "lucia")
    mati = await add_user(session, "mati")
    workshop = await add_group(session, "Taller", lucia)
    other = await add_group(session, "Otro", lucia)
    items = SqlAlchemyItemRepository(session)
    saw = new_item(lucia, "Sierra", workshop)
    book = new_item(lucia, "Rayuela", other)
    hammer = new_item(mati, "Martillo", workshop)
    for item in (saw, book, hammer):
        await items.add(item)

    await items.remove_from_group(workshop.id, lucia.id)

    assert await items.get(saw.id) == replace(saw, group_id=None)
    assert await items.get(book.id) == book
    assert await items.get(hammer.id) == hammer
    assert await SqlAlchemyGroupRepository(session).get(workshop.id) == workshop
