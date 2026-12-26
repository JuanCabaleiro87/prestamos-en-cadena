"""Objetos en juego de un miembro dentro de un grupo (RN-08).

PROVISORIO: todavía no existen los objetos ni los préstamos, así que nadie tiene objetos
en juego. El cambio 4 (pedidos y préstamos) reemplaza `NoItemsYet` por una consulta real
a la base, que implemente el mismo puerto `ItemsInPlay`. Los casos de uso y la regla del
dominio (`ensure_nothing_in_play`) no cambian.
"""

from uuid import UUID


class NoItemsYet:
    """Implementa `ItemsInPlay` respondiendo siempre que no hay objetos en juego."""

    async def has_items_in_play(self, group_id: UUID, user_id: UUID) -> bool:
        return False
