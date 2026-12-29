"""La cadena de custodia: los cambios de mano de cada objeto (RN-22, RN-27, RN-28).

Cada entrega confirmada agrega un evento. Los eventos nunca se editan ni se borran, y
quién tiene el objeto ahora se deduce del último (o es su dueño, si no hay ninguno).
"""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class CustodyEvent:
    """El objeto pasó de `from_user_id` a `to_user_id` en `occurred_at`, por un pedido."""

    id: UUID
    item_id: UUID
    transfer_id: UUID
    from_user_id: UUID
    to_user_id: UUID
    occurred_at: datetime
