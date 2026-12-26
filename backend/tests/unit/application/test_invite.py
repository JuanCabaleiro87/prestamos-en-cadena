"""Casos de uso: invitar a un usuario y cancelar una invitación (RN-06)."""

from datetime import timedelta
from uuid import uuid7

import pytest

from prestamos.application.groups import create_group
from prestamos.application.memberships import (
    MembershipPorts,
    cancel_invitation,
    invite_user,
    list_group_invitations,
)
from prestamos.domain.groups import Group, Membership
from prestamos.domain.invitations import (
    AlreadyInvitedError,
    AlreadyMemberError,
    Invitation,
    InvitationNotFoundError,
    InvitationNotPendingError,
    InvitationStatus,
)
from prestamos.domain.users import User, UserNotFoundError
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


async def invite(ports: MembershipPorts, group: Group, username: str, inviter: User) -> Invitation:
    return await invite_user(group, username, inviter, ports=ports)


async def test_invitation_is_pending_for_the_invitee(
    fakes: Fakes, ports: MembershipPorts, workshop: Group, mati: User, lucia: User
) -> None:
    invitation = await invite(ports, workshop, "Lucia", mati)

    assert invitation.group_id == workshop.id
    assert invitation.invitee_id == lucia.id
    assert invitation.invited_by == mati.id
    assert invitation.status is InvitationStatus.PENDING
    assert invitation.created_at == NOW
    assert [p.id for p in await fakes.invitations.list_pending_for_invitee(lucia.id)] == [
        invitation.id
    ]


@pytest.mark.parametrize("username", ["nadie", "no valido!"])
async def test_unknown_user(
    fakes: Fakes, ports: MembershipPorts, workshop: Group, mati: User, username: str
) -> None:
    with pytest.raises(UserNotFoundError):
        await invite(ports, workshop, username, mati)


async def test_already_a_member(
    fakes: Fakes, ports: MembershipPorts, workshop: Group, mati: User, lucia: User
) -> None:
    await fakes.groups.add_member(Membership(group_id=workshop.id, user_id=lucia.id, joined_at=NOW))

    with pytest.raises(AlreadyMemberError):
        await invite(ports, workshop, "lucia", mati)


async def test_already_invited(
    fakes: Fakes, ports: MembershipPorts, workshop: Group, mati: User, lucia: User
) -> None:
    await invite(ports, workshop, "lucia", mati)

    with pytest.raises(AlreadyInvitedError):
        await invite(ports, workshop, "lucia", mati)


async def test_can_invite_again_after_a_rejection(
    fakes: Fakes, ports: MembershipPorts, workshop: Group, mati: User, lucia: User
) -> None:
    first = await invite(ports, workshop, "lucia", mati)
    await fakes.invitations.save(first.reject(NOW))

    second = await invite(ports, workshop, "lucia", mati)

    assert second.id != first.id
    assert second.status is InvitationStatus.PENDING


async def test_cancel_pending_invitation(
    fakes: Fakes, ports: MembershipPorts, workshop: Group, mati: User, lucia: User
) -> None:
    invitation = await invite(ports, workshop, "lucia", mati)
    fakes.clock.advance(timedelta(hours=1))

    await cancel_invitation(workshop, invitation.id, ports=ports)

    cancelled = await fakes.invitations.get_for_update(invitation.id)
    assert cancelled is not None
    assert cancelled.status is InvitationStatus.CANCELLED
    assert cancelled.responded_at == NOW + timedelta(hours=1)
    assert await fakes.invitations.list_pending_for_invitee(lucia.id) == []


async def test_cannot_cancel_an_answered_invitation(
    fakes: Fakes, ports: MembershipPorts, workshop: Group, mati: User, lucia: User
) -> None:
    invitation = await invite(ports, workshop, "lucia", mati)
    await fakes.invitations.save(invitation.accept(NOW))

    with pytest.raises(InvitationNotPendingError):
        await cancel_invitation(workshop, invitation.id, ports=ports)


async def test_cannot_cancel_an_invitation_of_another_group(
    fakes: Fakes, ports: MembershipPorts, workshop: Group, mati: User, lucia: User
) -> None:
    other = await create_group("Otro", None, mati, groups=fakes.groups, clock=fakes.clock)
    invitation = await invite(ports, other, "lucia", mati)

    with pytest.raises(InvitationNotFoundError):
        await cancel_invitation(workshop, invitation.id, ports=ports)
    with pytest.raises(InvitationNotFoundError):
        await cancel_invitation(workshop, uuid7(), ports=ports)


async def test_group_invitations_are_the_pending_ones(
    fakes: Fakes, ports: MembershipPorts, workshop: Group, mati: User, lucia: User
) -> None:
    ana = await add_user(fakes.users, "ana")
    answered = await invite(ports, workshop, "ana", mati)
    await fakes.invitations.save(answered.reject(NOW))
    pending = await invite(ports, workshop, "lucia", mati)

    listed = await list_group_invitations(workshop, ports=ports)

    assert [(p.id, p.invitee_id) for p in listed] == [(pending.id, lucia.id)]
    assert ana.id not in {p.invitee_id for p in listed}
