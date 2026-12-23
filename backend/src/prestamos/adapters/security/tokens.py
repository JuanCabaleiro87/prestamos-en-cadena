"""Tokens de sesión firmados con JWT (HS256).

El token lleva el id del usuario (`sub`), cuándo se emitió (`iat`) y cuándo vence (`exp`).
Las dos fechas salen del reloj inyectado, y el vencimiento se compara contra ese mismo reloj
y no contra la hora del sistema: así los tests pueden avanzar el tiempo 7 días sin esperarlos.
"""

from datetime import datetime
from uuid import UUID

import jwt

from prestamos.domain.sessions import SESSION_DURATION

_ALGORITHM = "HS256"
_REQUIRED_CLAIMS = ["sub", "iat", "exp"]


class JwtSessionTokens:
    """Implementa el puerto `SessionTokens`."""

    def __init__(self, secret: str) -> None:
        self._secret = secret

    def issue(self, user_id: UUID, now: datetime) -> str:
        claims = {
            "sub": str(user_id),
            "iat": int(now.timestamp()),
            "exp": int((now + SESSION_DURATION).timestamp()),
        }
        # PyJWT anota la clave con tipos de `cryptography`, que no está instalada (solo se usa
        # HS256, que no la necesita), y pyright los ve como desconocidos.
        return jwt.encode(claims, self._secret, algorithm=_ALGORITHM)  # pyright: ignore[reportUnknownMemberType]

    def read(self, token: str, now: datetime) -> UUID | None:
        try:
            # Misma razón que en `issue`: los tipos de la clave vienen de `cryptography`.
            claims = jwt.decode(  # pyright: ignore[reportUnknownMemberType]
                token,
                self._secret,
                # Fijar el algoritmo impide que un token con `alg: none` pase sin firma.
                algorithms=[_ALGORITHM],
                # Las fechas se verifican abajo con el reloj inyectado, no con la hora del sistema.
                options={"require": _REQUIRED_CLAIMS, "verify_exp": False, "verify_iat": False},
            )
            expires_at = int(claims["exp"])
            user_id = UUID(str(claims["sub"]))
        # Firma inválida, formato roto o claims faltantes; o `exp` y `sub` con un valor inválido.
        except jwt.InvalidTokenError, ValueError, TypeError:
            return None
        if now.timestamp() >= expires_at:
            return None
        return user_id
