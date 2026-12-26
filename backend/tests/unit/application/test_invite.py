"""Casos de uso: invitar a un usuario y cancelar una invitación (RN-06)."""

from datetime import timedelta
from uuid import uuid7

import pytest

from prestamos.application.groups import create_group
from prestamos.application.memberships import cancel_invitation, invite_user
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


async def invite(fakes: Fakes, group: Group, username: str, inviter: User) -> Invitation:
    return await invite_user(
        group,
        username,
        inviter,
        users=fakes.users,
        groups=fakes.groups,
        invitations=fakes.invitations,
        clock=fakes.clock,
    )


async def test_invitation_is_pending_for_the_invitee(
    fakes: Fakes, workshop: Group, mati: User, lucia: User
) -> None:
    invitation = await invite(fakes, workshop, "Lucia", mati)

    assert invitation.group_id == workshop.id
    assert invitation.invitee_id == lucia.id
    assert invitation.invited_by == mati.id
    assert invitation.status is InvitationStatus.PENDING
    assert invitation.created_at == NOW
    assert [p.id for p in await fakes.invitations.list_pending_for_invitee(lucia.id)] == [
        invitation.id
    ]


@pytest.mark.parametrize("username", ["nadie", "no valido!"])
async def test_unknown_user(fakes: Fakes, workshop: Group, mati: User, username: str) -> None:
    with pytest.raises(UserNotFoundError):
        await invite(fakes, workshop, username, mati)


async def test_already_a_member(fakes: Fakes, workshop: Group, mati: User, lucia: User) -> None:
    await fakes.groups.add_member(Membership(group_id=workshop.id, user_id=lucia.id, joined_at=NOW))

    with pytest.raises(AlreadyMemberError):
        await invite(fakes, workshop, "lucia", mati)


async def test_already_invited(fakes: Fakes, workshop: Group, mati: User, lucia: User) -> None:
    await invite(fakes, workshop, "lucia", mati)

    with pytest.raises(AlreadyInvitedError):
        await invite(fakes, workshop, "lucia", mati)


async def test_can_invite_again_after_a_rejection(
    fakes: Fakes, workshop: Group, mati: User, lucia: User
) -> None:
    first = await invite(fakes, workshop, "lucia", mati)
    await fakes.invitations.save(first.reject(NOW))

    second = await invite(fakes, workshop, "lucia", mati)

    assert second.id != first.id
    assert second.status is InvitationStatus.PENDING


async def test_cancel_pending_invitation(
    fakes: Fakes, workshop: Group, mati: User, lucia: User
) -> None:
    invitation = await invite(fakes, workshop, "lucia", mati)
    fakes.clock.advance(timedelta(hours=1))

    await cancel_invitation(
        workshop, invitation.id, invitations=fakes.invitations, clock=fakes.clock
    )

    cancelled = await fakes.invitations.get_for_update(invitation.id)
    assert cancelled is not None
    assert cancelled.status is InvitationStatus.CANCELLED
    assert cancelled.responded_at == NOW + timedelta(hours=1)
    assert await fakes.invitations.list_pending_for_invitee(lucia.id) == []


async def test_cannot_cancel_an_answered_invitation(
    fakes: Fakes, workshop: Group, mati: User, lucia: User
) -> None:
    invitation = await invite(fakes, workshop, "lucia", mati)
    await fakes.invitations.save(invitation.accept(NOW))

    with pytest.raises(InvitationNotPendingError):
        await cancel_invitation(
            workshop, invitation.id, invitations=fakes.invitations, clock=fakes.clock
        )


async def test_cannot_cancel_an_invitation_of_another_group(
    fakes: Fakes, workshop: Group, mati: User, lucia: User
) -> None:
    other = await create_group("Otro", None, mati, groups=fakes.groups, clock=fakes.clock)
    invitation = await invite(fakes, other, "lucia", mati)

    with pytest.raises(InvitationNotFoundError):
        await cancel_invitation(
            workshop, invitation.id, invitations=fakes.invitations, clock=fakes.clock
        )
    with pytest.raises(InvitationNotFoundError):
        await cancel_invitation(workshop, uuid7(), invitations=fakes.invitations, clock=fakes.clock)
