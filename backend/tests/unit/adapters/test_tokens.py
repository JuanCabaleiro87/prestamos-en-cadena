"""Tokens de sesión con JWT, con el vencimiento calculado según el reloj inyectado."""

import base64
import hashlib
import hmac
import json
from datetime import timedelta
from uuid import uuid7

import pytest

from prestamos.adapters.security.tokens import JwtSessionTokens
from prestamos.domain.sessions import SESSION_DURATION
from tests.fakes import NOW

SECRET = "un-secreto-de-prueba-de-32-caracteres"
USER_ID = uuid7()
FAR_FUTURE = 9_999_999_999


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def encode_jwt(claims: dict[str, object], *, secret: str | None) -> str:
    """Arma un JWT a mano: header y claims en base64, y la firma HMAC-SHA256 de los dos.

    Con `secret=None` arma un token sin firma (`alg: none`).
    """
    header = {"alg": "HS256" if secret else "none", "typ": "JWT"}
    signing_input = f"{b64url(json.dumps(header).encode())}.{b64url(json.dumps(claims).encode())}"
    if secret is None:
        return f"{signing_input}."
    signature = hmac.new(secret.encode(), signing_input.encode(), hashlib.sha256).digest()
    return f"{signing_input}.{b64url(signature)}"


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
    forged_payload = b64url(json.dumps({"sub": str(uuid7()), "iat": 0, "exp": FAR_FUTURE}).encode())

    assert tokens.read(f"{header}.{forged_payload}.{signature}", NOW) is None


def test_rejects_a_token_signed_with_another_secret(tokens: JwtSessionTokens) -> None:
    other = JwtSessionTokens("otro-secreto-de-prueba-de-32-caracteres")

    assert tokens.read(other.issue(USER_ID, NOW), NOW) is None


def test_rejects_an_unsigned_token(tokens: JwtSessionTokens) -> None:
    """Un token con `alg: none` no tiene firma: aceptarlo dejaría a cualquiera ser otro usuario."""
    unsigned = encode_jwt({"sub": str(USER_ID), "iat": 0, "exp": FAR_FUTURE}, secret=None)

    assert tokens.read(unsigned, NOW) is None


@pytest.mark.parametrize(
    "claims",
    [
        {"sub": str(USER_ID), "iat": 0},
        {"sub": "no-es-un-uuid", "iat": 0, "exp": FAR_FUTURE},
    ],
    ids=["sin-vencimiento", "sub-invalido"],
)
def test_rejects_tokens_with_invalid_claims(
    tokens: JwtSessionTokens, claims: dict[str, object]
) -> None:
    assert tokens.read(encode_jwt(claims, secret=SECRET), NOW) is None


def test_rejects_garbage(tokens: JwtSessionTokens) -> None:
    assert tokens.read("esto-no-es-un-jwt", NOW) is None


def test_hand_made_token_with_valid_claims_is_accepted(tokens: JwtSessionTokens) -> None:
    """Control del helper: si esto falla, los rechazos de arriba no prueban nada."""
    token = encode_jwt({"sub": str(USER_ID), "iat": 0, "exp": FAR_FUTURE}, secret=SECRET)

    assert tokens.read(token, NOW) == USER_ID
