"""Casos de uso: ver mis invitaciones, aceptarlas y rechazarlas (RN-06)."""

from datetime import timedelta
from uuid import uuid7

import pytest

from prestamos.application.groups import create_group
from prestamos.application.memberships import (
    MembershipPorts,
    accept_invitation,
    invite_user,
    list_my_invitations,
    reject_invitation,
)
from prestamos.domain.groups import Group, Membership
from prestamos.domain.invitations import (
    Invitation,
    InvitationNotFoundError,
    InvitationNotPendingError,
    InvitationStatus,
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
async def workshop(mati: User, fakes: Fakes) -> Group:
    return await create_group("Taller", None, mati, groups=fakes.groups, clock=fakes.clock)


@pytest.fixture
async def invitation(
    workshop: Group, mati: User, lucia: User, ports: MembershipPorts
) -> Invitation:
    return await invite_user(workshop, lucia.username, mati, ports=ports)


async def test_lists_my_pending_invitations_with_names(
    invitation: Invitation, lucia: User, ports: MembershipPorts
) -> None:
    [pending] = await list_my_invitations(lucia, ports=ports)

    assert pending.id == invitation.id
    assert pending.group_name == "Taller"
    assert pending.invited_by_username == "mati"


async def test_accepting_makes_me_a_member(
    invitation: Invitation, workshop: Group, lucia: User, fakes: Fakes, ports: MembershipPorts
) -> None:
    fakes.clock.advance(timedelta(hours=2))

    group = await accept_invitation(invitation.id, lucia, ports=ports)

    assert group == workshop
    assert await fakes.groups.get_membership(workshop.id, lucia.id) == Membership(
        group_id=workshop.id, user_id=lucia.id, joined_at=NOW + timedelta(hours=2)
    )
    accepted = await fakes.invitations.get_for_update(invitation.id)
    assert accepted is not None
    assert accepted.status is InvitationStatus.ACCEPTED
    assert await list_my_invitations(lucia, ports=ports) == []


async def test_rejecting_does_not_make_me_a_member(
    invitation: Invitation, workshop: Group, lucia: User, fakes: Fakes, ports: MembershipPorts
) -> None:
    await reject_invitation(invitation.id, lucia, ports=ports)

    assert await fakes.groups.get_membership(workshop.id, lucia.id) is None
    rejected = await fakes.invitations.get_for_update(invitation.id)
    assert rejected is not None
    assert rejected.status is InvitationStatus.REJECTED


async def test_someone_elses_invitation_does_not_exist_for_me(
    invitation: Invitation, mati: User, ports: MembershipPorts
) -> None:
    with pytest.raises(InvitationNotFoundError):
        await accept_invitation(invitation.id, mati, ports=ports)
    with pytest.raises(InvitationNotFoundError):
        await reject_invitation(invitation.id, mati, ports=ports)
    with pytest.raises(InvitationNotFoundError):
        await accept_invitation(uuid7(), mati, ports=ports)


async def test_cannot_answer_twice(
    invitation: Invitation, workshop: Group, lucia: User, fakes: Fakes, ports: MembershipPorts
) -> None:
    await reject_invitation(invitation.id, lucia, ports=ports)

    with pytest.raises(InvitationNotPendingError):
        await accept_invitation(invitation.id, lucia, ports=ports)
    assert await fakes.groups.get_membership(workshop.id, lucia.id) is None
