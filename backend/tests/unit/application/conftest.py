"""Fakes de los puertos para los tests de los casos de uso."""

import pytest

from tests.fakes import (
    NOW,
    FakePasswordHasher,
    FakeSessionTokens,
    FixedClock,
    InMemoryUserRepository,
)


@pytest.fixture
def users() -> InMemoryUserRepository:
    return InMemoryUserRepository()


@pytest.fixture
def hasher() -> FakePasswordHasher:
    return FakePasswordHasher()


@pytest.fixture
def tokens() -> FakeSessionTokens:
    return FakeSessionTokens()


@pytest.fixture
def clock() -> FixedClock:
    return FixedClock(NOW)
