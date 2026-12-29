"""Casos de uso: quitar a un miembro y salir de un grupo (RN-07, RN-08, RN-08a, S-04)."""

from dataclasses import replace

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
from tests.fakes import NOW, Fakes, add_item, add_user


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


async def test_leaving_leaves_own_items_of_that_group_without_group(
    workshop: Group, mati: User, lucia: User, fakes: Fakes, ports: MembershipPorts
) -> None:
    other = await create_group("Otro", None, lucia, groups=fakes.groups, clock=fakes.clock)
    saw = await add_item(fakes.items, lucia, name="Sierra", group=workshop)
    book = await add_item(fakes.items, lucia, name="Rayuela", group=other)
    hammer = await add_item(fakes.items, mati, name="Martillo", group=workshop)

    await leave_group(workshop, lucia, ports=ports)

    assert (await fakes.items.get(saw.id)) == replace(saw, group_id=None)
    assert await fakes.items.get(book.id) == book
    assert await fakes.items.get(hammer.id) == hammer


async def test_removed_member_items_of_that_group_stay_without_group(
    workshop: Group, lucia: User, fakes: Fakes, ports: MembershipPorts
) -> None:
    saw = await add_item(fakes.items, lucia, name="Sierra", group=workshop)

    await remove_member(workshop, lucia.id, ports=ports)

    assert (await fakes.items.get(saw.id)) == replace(saw, group_id=None)


async def test_items_stay_in_the_group_if_the_member_cannot_leave(
    workshop: Group, lucia: User, fakes: Fakes, ports: MembershipPorts
) -> None:
    saw = await add_item(fakes.items, lucia, name="Sierra", group=workshop)
    fakes.items_in_play.in_play.add((workshop.id, lucia.id))

    with pytest.raises(MemberHasItemsInPlayError):
        await leave_group(workshop, lucia, ports=ports)

    assert await fakes.items.get(saw.id) == saw


async def test_leaving_locks_the_membership_and_then_the_items(
    workshop: Group, lucia: User, fakes: Fakes, ports: MembershipPorts
) -> None:
    """Antes de verificar RN-08, para que un pedido simultáneo no se cuele (ADR 0006)."""
    await leave_group(workshop, lucia, ports=ports)

    assert fakes.items.db.locks == [
        ("membership_for_update", lucia.id),
        ("owned_items", lucia.id),
    ]
