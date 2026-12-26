"""Repositorio de invitaciones contra PostgreSQL."""

from dataclasses import replace
from datetime import timedelta
from uuid import uuid7

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from prestamos.adapters.persistence.invitations import SqlAlchemyInvitationRepository
from prestamos.domain.groups import Group
from prestamos.domain.invitations import AlreadyInvitedError, Invitation, InvitationStatus
from prestamos.domain.users import User
from tests.fakes import NOW
from tests.integration.persistence_helpers import add_group, add_user


def make_invitation(group: Group, invitee: User, inviter: User) -> Invitation:
    return Invitation(
        id=uuid7(),
        group_id=group.id,
        invitee_id=invitee.id,
        invited_by=inviter.id,
        status=InvitationStatus.PENDING,
        created_at=NOW,
        responded_at=None,
    )


async def test_add_read_and_save(session: AsyncSession) -> None:
    mati = await add_user(session, "mati")
    lucia = await add_user(session, "lucia")
    workshop = await add_group(session, "Taller", mati)
    invitations = SqlAlchemyInvitationRepository(session)
    invitation = make_invitation(workshop, lucia, mati)

    await invitations.add(invitation)

    assert await invitations.get_for_update(invitation.id) == invitation
    assert await invitations.get_for_update(uuid7()) is None

    accepted = invitation.accept(NOW + timedelta(hours=1))
    await invitations.save(accepted)

    assert await invitations.get_for_update(invitation.id) == accepted


async def test_pending_lists_with_names(session: AsyncSession) -> None:
    mati = await add_user(session, "mati")
    lucia = await add_user(session, "lucia")
    ana = await add_user(session, "ana")
    workshop = await add_group(session, "Taller", mati)
    invitations = SqlAlchemyInvitationRepository(session)
    first = make_invitation(workshop, lucia, mati)
    second = replace(first, id=uuid7(), invitee_id=ana.id)
    answered = make_invitation(await add_group(session, "Otro", mati), ana, mati)
    for invitation in (first, second, answered):
        await invitations.add(invitation)
    await invitations.save(answered.reject(NOW))

    for_group = await invitations.list_pending_for_group(workshop.id)
    for_ana = await invitations.list_pending_for_invitee(ana.id)

    assert [(p.invitee_username, p.group_name, p.invited_by_username) for p in for_group] == [
        ("lucia", "Taller", "mati"),
        ("ana", "Taller", "mati"),
    ]
    assert [p.id for p in for_ana] == [second.id]


async def test_second_pending_invitation_is_rejected_and_the_transaction_survives(
    session: AsyncSession,
) -> None:
    mati = await add_user(session, "mati")
    lucia = await add_user(session, "lucia")
    workshop = await add_group(session, "Taller", mati)
    invitations = SqlAlchemyInvitationRepository(session)
    first = make_invitation(workshop, lucia, mati)
    await invitations.add(first)

    with pytest.raises(AlreadyInvitedError):
        await invitations.add(make_invitation(workshop, lucia, mati))

    # Después de responder la primera, se puede volver a invitar.
    await invitations.save(first.reject(NOW))
    await invitations.add(make_invitation(workshop, lucia, mati))
    assert len(await invitations.list_pending_for_group(workshop.id)) == 1


async def test_get_for_update_locks_the_row(engine: AsyncEngine) -> None:
    async with AsyncSession(engine) as setup, setup.begin():
        mati = await add_user(setup, "mati")
        lucia = await add_user(setup, "lucia")
        invitation = make_invitation(await add_group(setup, "Taller", mati), lucia, mati)
        await SqlAlchemyInvitationRepository(setup).add(invitation)

    async with AsyncSession(engine) as first, first.begin():
        await SqlAlchemyInvitationRepository(first).get_for_update(invitation.id)

        async with AsyncSession(engine) as second, second.begin():
            # Sin el bloqueo, la lectura de la segunda sesión no esperaría a la primera.
            await second.execute(text("SET LOCAL lock_timeout = '200ms'"))
            with pytest.raises(DBAPIError, match="lock"):
                await SqlAlchemyInvitationRepository(second).get_for_update(invitation.id)
