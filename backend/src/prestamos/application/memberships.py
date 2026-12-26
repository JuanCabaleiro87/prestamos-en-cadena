"""Casos de uso de las membresías: invitar, responder, quitar y salir (RN-06 a RN-08a).

Los que reciben un `Group` ya autorizado (por ejemplo, con `get_admin_group`) no vuelven a
verificar quién es el usuario: eso lo garantiza quien los llama.
"""

from prestamos.domain.groups import Group
from prestamos.domain.invitations import (
    CANDIDATE_SEARCH_LIMIT,
    CANDIDATE_SEARCH_MIN_LENGTH,
    SearchTextTooShortError,
)
from prestamos.domain.users import User
from prestamos.ports.users import UserRepository


async def search_candidates(group: Group, text: str, *, users: UserRepository) -> list[User]:
    """Usuarios para invitar a `group` cuyo nombre contiene `text`, sin distinguir mayúsculas.

    No incluye a los miembros (el administrador también lo es) ni a quienes ya tienen una
    invitación pendiente.
    """
    normalized = text.strip().lower()
    if len(normalized) < CANDIDATE_SEARCH_MIN_LENGTH:
        raise SearchTextTooShortError
    return await users.search_candidates(group.id, normalized, CANDIDATE_SEARCH_LIMIT)
