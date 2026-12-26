"""Repositorio de grupos y membresías contra PostgreSQL."""

from dataclasses import replace
from datetime import timedelta
from uuid import uuid7

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.groups import SqlAlchemyGroupRepository
from prestamos.domain.groups import Membership
from tests.fakes import NOW
from tests.integration.persistence_helpers import add_group, add_user


async def test_add_get_and_update(session: AsyncSession) -> None:
    mati = await add_user(session, "mati")
    groups = SqlAlchemyGroupRepository(session)
    workshop = await add_group(session, "Taller", mati)

    assert await groups.get(workshop.id) == workshop
    assert await groups.get(uuid7()) is None

    edited = replace(workshop, name="Taller del barrio", description="Herramientas")
    await groups.update(edited)

    assert await groups.get(workshop.id) == edited


async def test_memberships(session: AsyncSession) -> None:
    mati = await add_user(session, "mati")
    lucia = await add_user(session, "lucia")
    groups = SqlAlchemyGroupRepository(session)
    workshop = await add_group(session, "Taller", mati)
    membership = Membership(group_id=workshop.id, user_id=lucia.id, joined_at=NOW)

    await groups.add_member(membership)

    assert await groups.get_membership(workshop.id, lucia.id) == membership

    await groups.remove_member(workshop.id, lucia.id)

    assert await groups.get_membership(workshop.id, lucia.id) is None


async def test_members_by_arrival_with_their_usernames(session: AsyncSession) -> None:
    mati = await add_user(session, "mati")
    lucia = await add_user(session, "lucia")
    ana = await add_user(session, "ana")
    groups = SqlAlchemyGroupRepository(session)
    workshop = await add_group(session, "Taller", mati)
    await groups.add_member(
        Membership(group_id=workshop.id, user_id=ana.id, joined_at=NOW + timedelta(days=2))
    )
    await groups.add_member(
        Membership(group_id=workshop.id, user_id=lucia.id, joined_at=NOW + timedelta(days=1))
    )

    members = await groups.list_members(workshop.id)

    assert [(m.username, m.joined_at) for m in members] == [
        ("mati", NOW),
        ("lucia", NOW + timedelta(days=1)),
        ("ana", NOW + timedelta(days=2)),
    ]


async def test_my_groups_by_name_with_role_and_member_count(session: AsyncSession) -> None:
    mati = await add_user(session, "mati")
    lucia = await add_user(session, "lucia")
    groups = SqlAlchemyGroupRepository(session)
    workshop = await add_group(session, "Taller", mati)
    library = await add_group(session, "Biblioteca", lucia)
    await add_group(session, "Ajeno", lucia)
    await groups.add_member(Membership(group_id=library.id, user_id=mati.id, joined_at=NOW))

    summaries = await groups.list_for_member(mati.id)

    assert [(s.group, s.is_admin, s.member_count) for s in summaries] == [
        (library, False, 2),
        (workshop, True, 1),
    ]


async def test_duplicate_membership_is_rejected_by_the_database(session: AsyncSession) -> None:
    mati = await add_user(session, "mati")
    groups = SqlAlchemyGroupRepository(session)
    workshop = await add_group(session, "Taller", mati)

    with pytest.raises(IntegrityError):
        await groups.add_member(Membership(group_id=workshop.id, user_id=mati.id, joined_at=NOW))
