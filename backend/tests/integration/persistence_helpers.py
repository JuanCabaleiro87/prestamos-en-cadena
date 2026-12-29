"""Datos de prueba para los tests de los repositorios contra la base."""

from uuid import uuid7

from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.groups import SqlAlchemyGroupRepository
from prestamos.adapters.persistence.items import SqlAlchemyItemRepository
from prestamos.adapters.persistence.users import SqlAlchemyUserRepository
from prestamos.domain.groups import Group, Membership
from prestamos.domain.items import Item, ItemState
from prestamos.domain.users import User
from tests.fakes import NOW


async def add_user(session: AsyncSession, username: str) -> User:
    user = User(id=uuid7(), username=username, password_hash="hash", created_at=NOW)
    await SqlAlchemyUserRepository(session).add(user)
    return user


async def add_group(session: AsyncSession, name: str, admin: User) -> Group:
    """Un grupo con su administrador como primer miembro, como lo crea `create_group`."""
    group = Group(id=uuid7(), name=name, description=None, admin_id=admin.id, created_at=NOW)
    groups = SqlAlchemyGroupRepository(session)
    await groups.add(group)
    await groups.add_member(Membership(group_id=group.id, user_id=admin.id, joined_at=NOW))
    return group


async def add_member(session: AsyncSession, group: Group, user: User) -> None:
    await SqlAlchemyGroupRepository(session).add_member(
        Membership(group_id=group.id, user_id=user.id, joined_at=NOW)
    )


async def add_item(
    session: AsyncSession, owner: User, name: str = "Catán", group: Group | None = None
) -> Item:
    """Un objeto disponible de `owner`, guardado con el repositorio real."""
    item = Item(
        id=uuid7(),
        owner_id=owner.id,
        holder_id=owner.id,
        group_id=group.id if group else None,
        name=name,
        description=None,
        category="juegos-de-mesa",
        image_url=None,
        requires_approval=True,
        state=ItemState.AVAILABLE,
        created_at=NOW,
    )
    await SqlAlchemyItemRepository(session).add(item)
    return item
