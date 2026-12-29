"""Fakes de los puertos para los tests de los casos de uso.

Los repositorios en memoria comparten una misma `InMemoryDatabase`, como los reales
comparten la base. `fakes` los arma a todos, y cada fixture individual devuelve el suyo:
así un test que pide `users` y `fakes` recibe el mismo repositorio en los dos.
"""

from dataclasses import dataclass

import pytest

from prestamos.application.groups import create_group
from prestamos.application.items import ItemPorts
from prestamos.application.memberships import MembershipPorts
from prestamos.application.transfers import TransferPorts
from prestamos.domain.groups import Group, Membership
from prestamos.domain.users import User
from tests.fakes import (
    NOW,
    FakeItemsInPlay,
    FakePasswordHasher,
    Fakes,
    FakeSessionTokens,
    FixedClock,
    InMemoryCategoryRepository,
    InMemoryCustodyRepository,
    InMemoryDatabase,
    InMemoryGroupRepository,
    InMemoryInvitationRepository,
    InMemoryItemRepository,
    InMemoryTransferRepository,
    InMemoryUserRepository,
    add_user,
)


@pytest.fixture
def db() -> InMemoryDatabase:
    return InMemoryDatabase()


@pytest.fixture
def fakes(db: InMemoryDatabase) -> Fakes:
    categories = InMemoryCategoryRepository()
    return Fakes(
        users=InMemoryUserRepository(db),
        groups=InMemoryGroupRepository(db),
        invitations=InMemoryInvitationRepository(db),
        items_in_play=FakeItemsInPlay(),
        clock=FixedClock(NOW),
        categories=categories,
        items=InMemoryItemRepository(db, categories),
        transfers=InMemoryTransferRepository(db),
        custody=InMemoryCustodyRepository(db),
    )


@pytest.fixture
def users(fakes: Fakes) -> InMemoryUserRepository:
    return fakes.users


@pytest.fixture
def groups(fakes: Fakes) -> InMemoryGroupRepository:
    return fakes.groups


@pytest.fixture
def invitations(fakes: Fakes) -> InMemoryInvitationRepository:
    return fakes.invitations


@pytest.fixture
def items_in_play(fakes: Fakes) -> FakeItemsInPlay:
    return fakes.items_in_play


@pytest.fixture
def clock(fakes: Fakes) -> FixedClock:
    return fakes.clock


@pytest.fixture
def hasher() -> FakePasswordHasher:
    return FakePasswordHasher()


@pytest.fixture
def tokens() -> FakeSessionTokens:
    return FakeSessionTokens()


@pytest.fixture
def ports(fakes: Fakes) -> MembershipPorts:
    return MembershipPorts(
        users=fakes.users,
        groups=fakes.groups,
        invitations=fakes.invitations,
        items_in_play=fakes.items_in_play,
        items=fakes.items,
        clock=fakes.clock,
    )


@pytest.fixture
def item_ports(fakes: Fakes) -> ItemPorts:
    return ItemPorts(
        items=fakes.items, categories=fakes.categories, groups=fakes.groups, clock=fakes.clock
    )


@pytest.fixture
def transfer_ports(fakes: Fakes) -> TransferPorts:
    return TransferPorts(
        items=fakes.items,
        transfers=fakes.transfers,
        custody=fakes.custody,
        groups=fakes.groups,
        clock=fakes.clock,
    )


@dataclass(frozen=True)
class Circle:
    """Un grupo de tres: lucia lo administra, y mati y ana son miembros comunes."""

    group: Group
    lucia: User
    mati: User
    ana: User


@pytest.fixture
async def circle(fakes: Fakes) -> Circle:
    lucia, mati, ana = [await add_user(fakes.users, name) for name in ("lucia", "mati", "ana")]
    group = await create_group("Juegos", None, lucia, groups=fakes.groups, clock=fakes.clock)
    for member in (mati, ana):
        await fakes.groups.add_member(
            Membership(group_id=group.id, user_id=member.id, joined_at=NOW)
        )
    return Circle(group=group, lucia=lucia, mati=mati, ana=ana)
