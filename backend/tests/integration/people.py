"""Varios usuarios con sesión en el mismo test, cada uno con su propio cliente.

El fixture `sign_up` (en `conftest.py`) los crea.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from uuid import UUID

from httpx import AsyncClient


@dataclass(frozen=True)
class Person:
    """Un usuario registrado y su cliente, que guarda la cookie de su sesión."""

    id: UUID
    username: str
    client: AsyncClient


type SignUp = Callable[[str], Awaitable[Person]]
