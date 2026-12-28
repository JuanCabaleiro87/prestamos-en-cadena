"""Búsqueda de candidatos para invitar, contra PostgreSQL."""

from uuid import uuid7

from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.groups import SqlAlchemyGroupRepository
from prestamos.adapters.persistence.invitations import SqlAlchemyInvitationRepository
from prestamos.adapters.persistence.users import SqlAlchemyUserRepository
from prestamos.domain.groups import Group, Membership
from prestamos.domain.invitations import Invitation, InvitationStatus
from prestamos.domain.users import User
from tests.fakes import NOW
from tests.integration.persistence_helpers import add_group, add_user


async def search(session: AsyncSession, group: Group, text: str, limit: int = 10) -> list[str]:
    found = await SqlAlchemyUserRepository(session).search_candidates(group.id, text, limit)
    return [user.username for user in found]


async def invite(
    session: AsyncSession, group: Group, invitee: User, status: InvitationStatus
) -> None:
    invitation = Invitation(
        id=uuid7(),
        group_id=group.id,
        invitee_id=invitee.id,
        invited_by=group.admin_id,
        status=status,
        created_at=NOW,
        responded_at=None,
    )
    await SqlAlchemyInvitationRepository(session).add(invitation)


async def test_partial_match_by_name(session: AsyncSession) -> None:
    admin = await add_user(session, "admin")
    workshop = await add_group(session, "Taller", admin)
    for name in ("tomati", "mati", "matias_r", "lucia"):
        await add_user(session, name)

    assert await search(session, workshop, "ati") == ["mati", "matias_r", "tomati"]


async def test_like_wildcards_are_literal(session: AsyncSession) -> None:
    admin = await add_user(session, "admin")
    workshop = await add_group(session, "Taller", admin)
    for name in ("a_b", "axb", "a_bc"):
        await add_user(session, name)

    assert await search(session, workshop, "a_b") == ["a_b", "a_bc"]
    assert await search(session, workshop, "%") == []
    assert await search(session, workshop, "\\") == []


async def test_excludes_members_and_pending_invitees_only(session: AsyncSession) -> None:
    admin = await add_user(session, "ana_admin")
    workshop = await add_group(session, "Taller", admin)
    other = await add_group(session, "Otro", admin)
    member = await add_user(session, "ana_miembro")
    pending = await add_user(session, "ana_invitada")
    rejected = await add_user(session, "ana_rechazo")
    elsewhere = await add_user(session, "ana_de_otro")
    await add_user(session, "ana_libre")
    groups = SqlAlchemyGroupRepository(session)
    await groups.add_member(Membership(group_id=workshop.id, user_id=member.id, joined_at=NOW))
    await groups.add_member(Membership(group_id=other.id, user_id=elsewhere.id, joined_at=NOW))
    await invite(session, workshop, pending, InvitationStatus.PENDING)
    await invite(session, workshop, rejected, InvitationStatus.REJECTED)
    await invite(session, other, pending, InvitationStatus.PENDING)

    assert await search(session, workshop, "ana") == ["ana_de_otro", "ana_libre", "ana_rechazo"]


async def test_limit(session: AsyncSession) -> None:
    admin = await add_user(session, "admin")
    workshop = await add_group(session, "Taller", admin)
    for number in range(5):
        await add_user(session, f"user_{number}")

    assert await search(session, workshop, "user", limit=3) == ["user_0", "user_1", "user_2"]
