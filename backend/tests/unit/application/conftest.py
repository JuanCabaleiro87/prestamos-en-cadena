"""Fakes de los puertos para los tests de los casos de uso.

Los repositorios en memoria comparten una misma `InMemoryDatabase`, como los reales
comparten la base. `fakes` los arma a todos, y cada fixture individual devuelve el suyo:
así un test que pide `users` y `fakes` recibe el mismo repositorio en los dos.
"""

import pytest

from prestamos.application.items import ItemPorts
from prestamos.application.memberships import MembershipPorts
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
