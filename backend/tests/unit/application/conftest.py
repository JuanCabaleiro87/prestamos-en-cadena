"""Fakes de los puertos para los tests de los casos de uso.

Los repositorios en memoria comparten una misma `InMemoryDatabase`, como los reales
comparten la base.
"""

import pytest

from prestamos.application.memberships import MembershipPorts
from tests.fakes import (
    NOW,
    FakeItemsInPlay,
    FakePasswordHasher,
    Fakes,
    FakeSessionTokens,
    FixedClock,
    InMemoryDatabase,
    InMemoryGroupRepository,
    InMemoryInvitationRepository,
    InMemoryUserRepository,
)


@pytest.fixture
def db() -> InMemoryDatabase:
    return InMemoryDatabase()


@pytest.fixture
def users(db: InMemoryDatabase) -> InMemoryUserRepository:
    return InMemoryUserRepository(db)


@pytest.fixture
def groups(db: InMemoryDatabase) -> InMemoryGroupRepository:
    return InMemoryGroupRepository(db)


@pytest.fixture
def invitations(db: InMemoryDatabase) -> InMemoryInvitationRepository:
    return InMemoryInvitationRepository(db)


@pytest.fixture
def items_in_play() -> FakeItemsInPlay:
    return FakeItemsInPlay()


@pytest.fixture
def hasher() -> FakePasswordHasher:
    return FakePasswordHasher()


@pytest.fixture
def tokens() -> FakeSessionTokens:
    return FakeSessionTokens()


@pytest.fixture
def clock() -> FixedClock:
    return FixedClock(NOW)


@pytest.fixture
def fakes(
    users: InMemoryUserRepository,
    groups: InMemoryGroupRepository,
    invitations: InMemoryInvitationRepository,
    items_in_play: FakeItemsInPlay,
    clock: FixedClock,
) -> Fakes:
    return Fakes(
        users=users,
        groups=groups,
        invitations=invitations,
        items_in_play=items_in_play,
        clock=clock,
    )


@pytest.fixture
def ports(fakes: Fakes) -> MembershipPorts:
    return MembershipPorts(
        users=fakes.users,
        groups=fakes.groups,
        invitations=fakes.invitations,
        items_in_play=fakes.items_in_play,
        clock=fakes.clock,
    )
