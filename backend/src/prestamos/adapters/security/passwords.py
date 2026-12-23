"""Hash de contraseñas con argon2id.

Calcular o verificar un hash lleva decenas de milisegundos de CPU a propósito (así es caro
probar contraseñas por fuerza bruta). Si se hiciera en el event loop, ningún otro request
avanzaría mientras tanto: por eso cada cálculo corre en el threadpool de anyio, el mismo
que FastAPI usa para los endpoints sincrónicos.
"""

import secrets

import argon2
from anyio import to_thread
from argon2.exceptions import InvalidHashError, VerificationError


class Argon2PasswordHasher:
    """Implementa el puerto `PasswordHasher`.

    Por defecto usa los parámetros de argon2-cffi (perfil de bajo consumo de memoria del
    RFC 9106). Los tests pueden pasar un `argon2.PasswordHasher` con parámetros mínimos.
    """

    def __init__(self, hasher: argon2.PasswordHasher | None = None) -> None:
        self._hasher = hasher or argon2.PasswordHasher()
        self._dummy_hash: str | None = None

    async def hash(self, password: str) -> str:
        return await to_thread.run_sync(self._hasher.hash, password)

    async def verify(self, password_hash: str, password: str) -> bool:
        return await to_thread.run_sync(self._verify_sync, password_hash, password)

    async def dummy_verify(self, password: str) -> None:
        # Se calcula la primera vez que hace falta, para no frenar el arranque de la app.
        if self._dummy_hash is None:
            # La contraseña de relleno es al azar: nadie la conoce, así que nunca coincide.
            self._dummy_hash = await self.hash(secrets.token_urlsafe(32))
        await self.verify(self._dummy_hash, password)

    def _verify_sync(self, password_hash: str, password: str) -> bool:
        try:
            return self._hasher.verify(password_hash, password)
        # VerificationError: la contraseña no coincide. InvalidHashError: el hash está roto.
        except VerificationError, InvalidHashError:
            return False
