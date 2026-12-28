"""Casos de uso: quitar a un miembro y salir de un grupo (RN-07, RN-08, RN-08a)."""

import pytest

from prestamos.application.groups import create_group
from prestamos.application.memberships import MembershipPorts, leave_group, remove_member
from prestamos.domain.groups import (
    AdminCannotLeaveError,
    Group,
    MemberHasItemsInPlayError,
    MemberNotFoundError,
    Membership,
)
from prestamos.domain.users import User
from tests.fakes import NOW, Fakes, add_user


@pytest.fixture
async def mati(fakes: Fakes) -> User:
    return await add_user(fakes.users, "mati")


@pytest.fixture
async def lucia(fakes: Fakes) -> User:
    return await add_user(fakes.users, "lucia")


@pytest.fixture
async def workshop(mati: User, lucia: User, fakes: Fakes) -> Group:
    """Grupo de mati, con lucia como miembro común."""
    group = await create_group("Taller", None, mati, groups=fakes.groups, clock=fakes.clock)
    await fakes.groups.add_member(Membership(group_id=group.id, user_id=lucia.id, joined_at=NOW))
    return group


async def test_admin_removes_a_member(
    workshop: Group, lucia: User, fakes: Fakes, ports: MembershipPorts
) -> None:
    await remove_member(workshop, lucia.id, ports=ports)

    assert await fakes.groups.get_membership(workshop.id, lucia.id) is None


async def test_admin_cannot_remove_themselves(
    workshop: Group, mati: User, fakes: Fakes, ports: MembershipPorts
) -> None:
    with pytest.raises(AdminCannotLeaveError):
        await remove_member(workshop, mati.id, ports=ports)

    assert await fakes.groups.get_membership(workshop.id, mati.id) is not None


async def test_cannot_remove_someone_who_is_not_a_member(
    workshop: Group, fakes: Fakes, ports: MembershipPorts
) -> None:
    outsider = await add_user(fakes.users, "pedro")

    with pytest.raises(MemberNotFoundError):
        await remove_member(workshop, outsider.id, ports=ports)


async def test_cannot_remove_a_member_with_items_in_play(
    workshop: Group, lucia: User, fakes: Fakes, ports: MembershipPorts
) -> None:
    fakes.items_in_play.in_play.add((workshop.id, lucia.id))

    with pytest.raises(MemberHasItemsInPlayError):
        await remove_member(workshop, lucia.id, ports=ports)

    assert await fakes.groups.get_membership(workshop.id, lucia.id) is not None


async def test_member_leaves(
    workshop: Group, lucia: User, fakes: Fakes, ports: MembershipPorts
) -> None:
    await leave_group(workshop, lucia, ports=ports)

    assert await fakes.groups.get_membership(workshop.id, lucia.id) is None


async def test_admin_cannot_leave(
    workshop: Group, mati: User, fakes: Fakes, ports: MembershipPorts
) -> None:
    with pytest.raises(AdminCannotLeaveError):
        await leave_group(workshop, mati, ports=ports)

    assert await fakes.groups.get_membership(workshop.id, mati.id) is not None


async def test_cannot_leave_with_items_in_play(
    workshop: Group, lucia: User, fakes: Fakes, ports: MembershipPorts
) -> None:
    fakes.items_in_play.in_play.add((workshop.id, lucia.id))

    with pytest.raises(MemberHasItemsInPlayError):
        await leave_group(workshop, lucia, ports=ports)

    assert await fakes.groups.get_membership(workshop.id, lucia.id) is not None
