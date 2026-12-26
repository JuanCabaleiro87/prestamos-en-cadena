"""Casos de uso: abrir la sesión y saber quién la tiene."""

from datetime import timedelta

import pytest

from prestamos.application.auth import get_current_user, open_session, register_user
from prestamos.domain.sessions import SESSION_DURATION
from prestamos.domain.users import User
from tests.fakes import FakePasswordHasher, FakeSessionTokens, FixedClock, InMemoryUserRepository


@pytest.fixture
async def mati(
    users: InMemoryUserRepository, hasher: FakePasswordHasher, clock: FixedClock
) -> User:
    return await register_user("mati", "una-clave-larga", users=users, hasher=hasher, clock=clock)


async def test_valid_token_returns_the_user(
    mati: User, users: InMemoryUserRepository, tokens: FakeSessionTokens, clock: FixedClock
) -> None:
    token = open_session(mati, tokens=tokens, clock=clock)

    assert await get_current_user(token, users=users, tokens=tokens, clock=clock) == mati


async def test_session_still_valid_just_before_it_expires(
    mati: User, users: InMemoryUserRepository, tokens: FakeSessionTokens, clock: FixedClock
) -> None:
    token = open_session(mati, tokens=tokens, clock=clock)
    clock.advance(SESSION_DURATION - timedelta(seconds=1))

    assert await get_current_user(token, users=users, tokens=tokens, clock=clock) == mati


async def test_session_expires_after_seven_days(
    mati: User, users: InMemoryUserRepository, tokens: FakeSessionTokens, clock: FixedClock
) -> None:
    token = open_session(mati, tokens=tokens, clock=clock)
    clock.advance(SESSION_DURATION)

    assert await get_current_user(token, users=users, tokens=tokens, clock=clock) is None


async def test_unknown_token_returns_none(
    users: InMemoryUserRepository, tokens: FakeSessionTokens, clock: FixedClock
) -> None:
    assert (
        await get_current_user("token-inventado", users=users, tokens=tokens, clock=clock) is None
    )


async def test_deleted_account_returns_none(
    mati: User, users: InMemoryUserRepository, tokens: FakeSessionTokens, clock: FixedClock
) -> None:
    token = open_session(mati, tokens=tokens, clock=clock)
    del users.users[mati.id]

    assert await get_current_user(token, users=users, tokens=tokens, clock=clock) is None
