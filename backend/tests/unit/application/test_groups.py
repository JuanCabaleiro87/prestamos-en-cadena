"""Casos de uso: crear un grupo y listar los grupos de un usuario (RN-03, RN-04)."""

import pytest

from prestamos.application.groups import create_group, list_my_groups
from prestamos.domain.groups import InvalidGroupNameError, Membership
from tests.fakes import NOW, FixedClock, InMemoryGroupRepository, InMemoryUserRepository, add_user


async def test_creator_becomes_admin_and_first_member(
    users: InMemoryUserRepository, groups: InMemoryGroupRepository, clock: FixedClock
) -> None:
    juan = await add_user(users, "juan")

    group = await create_group(
        " Los del taller ", "  Herramientas del barrio ", juan, groups=groups, clock=clock
    )

    assert group.name == "Los del taller"
    assert group.description == "Herramientas del barrio"
    assert group.admin_id == juan.id
    assert group.created_at == NOW
    assert await groups.get(group.id) == group
    assert await groups.get_membership(group.id, juan.id) == Membership(
        group_id=group.id, user_id=juan.id, joined_at=NOW
    )


async def test_blank_description_is_stored_as_none(
    users: InMemoryUserRepository, groups: InMemoryGroupRepository, clock: FixedClock
) -> None:
    juan = await add_user(users, "juan")

    group = await create_group("Taller", "   ", juan, groups=groups, clock=clock)

    assert group.description is None


async def test_invalid_name_creates_nothing(
    users: InMemoryUserRepository, groups: InMemoryGroupRepository, clock: FixedClock
) -> None:
    juan = await add_user(users, "juan")

    with pytest.raises(InvalidGroupNameError):
        await create_group("ab", None, juan, groups=groups, clock=clock)

    assert await groups.list_for_member(juan.id) == []


async def test_lists_only_my_groups_by_name_with_my_role(
    users: InMemoryUserRepository, groups: InMemoryGroupRepository, clock: FixedClock
) -> None:
    juan = await add_user(users, "juan")
    lucia = await add_user(users, "lucia")
    taller = await create_group("Taller", None, juan, groups=groups, clock=clock)
    biblioteca = await create_group("Biblioteca", None, lucia, groups=groups, clock=clock)
    await create_group("Ajeno", None, lucia, groups=groups, clock=clock)
    await groups.add_member(Membership(group_id=biblioteca.id, user_id=juan.id, joined_at=NOW))

    summaries = await list_my_groups(juan, groups=groups)

    assert [(s.group.id, s.is_admin, s.member_count) for s in summaries] == [
        (biblioteca.id, False, 2),
        (taller.id, True, 1),
    ]


async def test_no_groups_yet(
    users: InMemoryUserRepository, groups: InMemoryGroupRepository
) -> None:
    juan = await add_user(users, "juan")

    assert await list_my_groups(juan, groups=groups) == []
