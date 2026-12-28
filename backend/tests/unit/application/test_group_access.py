"""Casos de uso de autorización por grupo (RN-02).

Para quien no es member, el grupo no existe: el mismo error que para un id inexistente.
Al member común se le dice que no es el administrador.
"""

from uuid import UUID, uuid7

import pytest

from prestamos.application.groups import create_group, get_admin_group, get_member_group
from prestamos.domain.groups import GroupNotFoundError, Membership, NotGroupAdminError
from prestamos.domain.users import User
from tests.fakes import NOW, FixedClock, InMemoryGroupRepository, InMemoryUserRepository, add_user


@pytest.fixture
async def people(users: InMemoryUserRepository) -> dict[str, User]:
    return {name: await add_user(users, name) for name in ("juan", "lucia", "pedro")}


@pytest.fixture
async def workshop_id(
    people: dict[str, User], groups: InMemoryGroupRepository, clock: FixedClock
) -> UUID:
    """Grupo de juan, con lucia como member común y pedro afuera."""
    group = await create_group("Taller", None, people["juan"], groups=groups, clock=clock)
    await groups.add_member(
        Membership(group_id=group.id, user_id=people["lucia"].id, joined_at=NOW)
    )
    return group.id


@pytest.mark.parametrize("name", ["juan", "lucia"])
async def test_members_get_the_group(
    name: str, people: dict[str, User], workshop_id: UUID, groups: InMemoryGroupRepository
) -> None:
    group = await get_member_group(workshop_id, people[name], groups=groups)

    assert group.id == workshop_id


async def test_outsider_and_missing_group_get_the_same_error(
    people: dict[str, User], workshop_id: UUID, groups: InMemoryGroupRepository
) -> None:
    with pytest.raises(GroupNotFoundError):
        await get_member_group(workshop_id, people["pedro"], groups=groups)
    with pytest.raises(GroupNotFoundError):
        await get_member_group(uuid7(), people["juan"], groups=groups)


async def test_admin_gets_the_group_to_manage(
    people: dict[str, User], workshop_id: UUID, groups: InMemoryGroupRepository
) -> None:
    group = await get_admin_group(workshop_id, people["juan"], groups=groups)

    assert group.id == workshop_id


async def test_common_member_is_not_the_admin(
    people: dict[str, User], workshop_id: UUID, groups: InMemoryGroupRepository
) -> None:
    with pytest.raises(NotGroupAdminError):
        await get_admin_group(workshop_id, people["lucia"], groups=groups)


async def test_outsider_trying_to_manage_does_not_see_the_group(
    people: dict[str, User], workshop_id: UUID, groups: InMemoryGroupRepository
) -> None:
    with pytest.raises(GroupNotFoundError):
        await get_admin_group(workshop_id, people["pedro"], groups=groups)
