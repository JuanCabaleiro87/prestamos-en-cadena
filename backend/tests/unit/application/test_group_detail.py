"""Casos de uso: ver el detalle de un grupo y editarlo."""

from datetime import timedelta

import pytest

from prestamos.application.groups import create_group, edit_group, get_group_detail
from prestamos.domain.groups import Group, InvalidGroupNameError, Membership
from prestamos.domain.users import User
from tests.fakes import NOW, FixedClock, InMemoryGroupRepository, InMemoryUserRepository, add_user


@pytest.fixture
async def juan(users: InMemoryUserRepository) -> User:
    return await add_user(users, "juan")


@pytest.fixture
async def workshop(juan: User, groups: InMemoryGroupRepository, clock: FixedClock) -> Group:
    return await create_group("Taller", "Herramientas", juan, groups=groups, clock=clock)


async def test_admin_comes_first_then_by_arrival(
    juan: User,
    workshop: Group,
    users: InMemoryUserRepository,
    groups: InMemoryGroupRepository,
) -> None:
    lucia = await add_user(users, "lucia")
    ana = await add_user(users, "ana")
    # El administrador figura con una fecha posterior para probar que el orden no es solo
    # por fecha: va primero igual.
    await groups.remove_member(workshop.id, juan.id)
    await groups.add_member(
        Membership(group_id=workshop.id, user_id=lucia.id, joined_at=NOW + timedelta(days=1))
    )
    await groups.add_member(
        Membership(group_id=workshop.id, user_id=ana.id, joined_at=NOW + timedelta(days=2))
    )
    await groups.add_member(
        Membership(group_id=workshop.id, user_id=juan.id, joined_at=NOW + timedelta(days=3))
    )

    detail = await get_group_detail(workshop, groups=groups)

    assert detail.group == workshop
    assert [member.username for member in detail.members] == ["juan", "lucia", "ana"]


async def test_edit_name_keeps_description(
    workshop: Group, groups: InMemoryGroupRepository
) -> None:
    edited = await edit_group(workshop, name="  Taller del barrio ", groups=groups)

    assert edited.name == "Taller del barrio"
    assert edited.description == "Herramientas"
    assert await groups.get(workshop.id) == edited


async def test_edit_description_keeps_name(
    workshop: Group, groups: InMemoryGroupRepository
) -> None:
    edited = await edit_group(workshop, description="Taladros y más", groups=groups)

    assert edited.name == "Taller"
    assert edited.description == "Taladros y más"


async def test_empty_description_clears_it(
    workshop: Group, groups: InMemoryGroupRepository
) -> None:
    edited = await edit_group(workshop, description="", groups=groups)

    assert edited.description is None


async def test_invalid_edit_changes_nothing(
    workshop: Group, groups: InMemoryGroupRepository
) -> None:
    with pytest.raises(InvalidGroupNameError):
        await edit_group(workshop, name="ab", groups=groups)

    assert await groups.get(workshop.id) == workshop
