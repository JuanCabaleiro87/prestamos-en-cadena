"""Tokens de sesión con JWT, con el vencimiento calculado según el reloj inyectado."""

from datetime import timedelta
from uuid import uuid7

import jwt
import pytest

from prestamos.adapters.security.tokens import JwtSessionTokens
from prestamos.domain.sessions import SESSION_DURATION
from tests.fakes import NOW

SECRET = "un-secreto-de-prueba-de-32-caracteres"
USER_ID = uuid7()


@pytest.fixture
def tokens() -> JwtSessionTokens:
    return JwtSessionTokens(SECRET)


def test_reads_the_user_of_a_token_it_issued(tokens: JwtSessionTokens) -> None:
    assert tokens.read(tokens.issue(USER_ID, NOW), NOW) == USER_ID


def test_still_valid_one_second_before_expiring(tokens: JwtSessionTokens) -> None:
    token = tokens.issue(USER_ID, NOW)

    assert tokens.read(token, NOW + SESSION_DURATION - timedelta(seconds=1)) == USER_ID


def test_expires_after_the_session_duration(tokens: JwtSessionTokens) -> None:
    token = tokens.issue(USER_ID, NOW)

    assert tokens.read(token, NOW + SESSION_DURATION) is None


def test_rejects_a_tampered_token(tokens: JwtSessionTokens) -> None:
    header, _payload, signature = tokens.issue(USER_ID, NOW).split(".")
    forged_payload = jwt.utils.base64url_encode(
        f'{{"sub":"{uuid7()}","iat":0,"exp":9999999999}}'.encode()
    ).decode()

    assert tokens.read(f"{header}.{forged_payload}.{signature}", NOW) is None


def test_rejects_a_token_signed_with_another_secret(tokens: JwtSessionTokens) -> None:
    other = JwtSessionTokens("otro-secreto-de-prueba-de-32-caracteres")

    assert tokens.read(other.issue(USER_ID, NOW), NOW) is None


def test_rejects_an_unsigned_token(tokens: JwtSessionTokens) -> None:
    """Un token con `alg: none` no tiene firma: aceptarlo dejaría a cualquiera ser otro usuario."""
    claims = {"sub": str(USER_ID), "iat": 0, "exp": 9999999999}
    unsigned = jwt.encode(claims, key="", algorithm="none")

    assert tokens.read(unsigned, NOW) is None


@pytest.mark.parametrize(
    "claims",
    [
        {"sub": str(USER_ID), "iat": 0},
        {"sub": "no-es-un-uuid", "iat": 0, "exp": 9999999999},
    ],
    ids=["sin-vencimiento", "sub-invalido"],
)
def test_rejects_tokens_with_invalid_claims(
    tokens: JwtSessionTokens, claims: dict[str, object]
) -> None:
    assert tokens.read(jwt.encode(claims, SECRET, algorithm="HS256"), NOW) is None


def test_rejects_garbage(tokens: JwtSessionTokens) -> None:
    assert tokens.read("esto-no-es-un-jwt", NOW) is None
