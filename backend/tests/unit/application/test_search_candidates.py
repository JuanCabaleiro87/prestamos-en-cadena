"""Caso de uso: buscar usuarios para invitar a un grupo (RN-06)."""

from uuid import uuid7

import pytest

from prestamos.application.groups import create_group
from prestamos.application.memberships import MembershipPorts, search_candidates
from prestamos.domain.groups import Group, Membership
from prestamos.domain.invitations import (
    CANDIDATE_SEARCH_LIMIT,
    Invitation,
    InvitationStatus,
    SearchTextTooShortError,
)
from prestamos.domain.users import User
from tests.fakes import (
    NOW,
    Fakes,
    FixedClock,
    InMemoryGroupRepository,
    InMemoryUserRepository,
    add_user,
)


@pytest.fixture
async def mati(users: InMemoryUserRepository) -> User:
    return await add_user(users, "mati")


@pytest.fixture
async def workshop(mati: User, groups: InMemoryGroupRepository, clock: FixedClock) -> Group:
    return await create_group("Taller", None, mati, groups=groups, clock=clock)


async def test_partial_match_ignoring_case(
    ports: MembershipPorts, workshop: Group, users: InMemoryUserRepository
) -> None:
    for name in ("matias_r", "lucia", "tomati"):
        await add_user(users, name)

    found = await search_candidates(workshop, "ATI", ports=ports)

    # mati es el administrador: no aparece.
    assert [user.username for user in found] == ["matias_r", "tomati"]


@pytest.mark.parametrize("text", ["m", " m ", ""])
async def test_text_too_short(
    ports: MembershipPorts, text: str, workshop: Group, users: InMemoryUserRepository
) -> None:
    with pytest.raises(SearchTextTooShortError):
        await search_candidates(workshop, text, ports=ports)


async def test_excludes_members_and_pending_invitees(
    ports: MembershipPorts,
    workshop: Group,
    mati: User,
    fakes: Fakes,
) -> None:
    users, groups, invitations = fakes.users, fakes.groups, fakes.invitations
    member = await add_user(users, "ana_miembro")
    pending_invitee = await add_user(users, "ana_invitada")
    rejected_invitee = await add_user(users, "ana_rechazo")
    await add_user(users, "ana_libre")
    await groups.add_member(Membership(group_id=workshop.id, user_id=member.id, joined_at=NOW))
    for invitee, status in (
        (pending_invitee, InvitationStatus.PENDING),
        (rejected_invitee, InvitationStatus.REJECTED),
    ):
        await invitations.add(
            Invitation(
                id=uuid7(),
                group_id=workshop.id,
                invitee_id=invitee.id,
                invited_by=mati.id,
                status=status,
                created_at=NOW,
                responded_at=None,
            )
        )

    found = await search_candidates(workshop, "ana", ports=ports)

    # Quien rechazó una invitación se puede volver a invitar.
    assert [user.username for user in found] == ["ana_libre", "ana_rechazo"]


async def test_returns_at_most_the_limit(
    ports: MembershipPorts, workshop: Group, users: InMemoryUserRepository
) -> None:
    for number in range(CANDIDATE_SEARCH_LIMIT + 5):
        await add_user(users, f"user_{number:02}")

    found = await search_candidates(workshop, "user", ports=ports)

    assert [user.username for user in found] == [
        f"user_{number:02}" for number in range(CANDIDATE_SEARCH_LIMIT)
    ]
