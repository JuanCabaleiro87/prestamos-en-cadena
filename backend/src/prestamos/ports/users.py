"""Puerto del repositorio de usuarios."""

from typing import Protocol
from uuid import UUID

from prestamos.domain.users import User


class UserRepository(Protocol):
    """Guarda y busca cuentas. Los nombres llegan siempre normalizados (en minúsculas)."""

    async def get_by_id(self, user_id: UUID) -> User | None: ...

    async def get_by_username(self, username: str) -> User | None: ...

    async def search_candidates(self, group_id: UUID, text: str, limit: int) -> list[User]:
        """Usuarios cuyo nombre contiene `text` (literal, ya en minúsculas), por nombre.

        Excluye a los miembros del grupo y a quienes tienen una invitación pendiente.
        """
        ...

    async def add(self, user: User) -> None:
        """Guarda una cuenta nueva.

        Lanza `UsernameTakenError` si el nombre ya existe, aunque el otro registro haya
        llegado al mismo tiempo: lo decide el almacenamiento, no una búsqueda previa.
        """
        ...
