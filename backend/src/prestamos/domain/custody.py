"""La cadena de custodia: los cambios de mano de cada objeto (RN-22, RN-27, RN-28).

Cada entrega confirmada agrega un evento. Los eventos nunca se editan ni se borran, y
quién tiene el objeto ahora se deduce del último (o es su dueño, si no hay ninguno).
Los tramos que ve el dueño (RN-29) también se deducen de ellos: no se guarda nada más.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

_DAY = timedelta(days=1)


@dataclass(frozen=True)
class CustodyEvent:
    """El objeto pasó de `from_user_id` a `to_user_id` en `occurred_at`, por un pedido."""

    id: UUID
    item_id: UUID
    transfer_id: UUID
    from_user_id: UUID
    to_user_id: UUID
    occurred_at: datetime


@dataclass(frozen=True)
class CustodyStretch:
    """Un tramo de la cadena: `holder_id` tuvo el objeto desde `since` hasta `until`.

    El tramo actual no tiene fin (`until` es `None`).
    """

    holder_id: UUID
    since: datetime
    until: datetime | None


def days_between(since: datetime, until: datetime) -> int:
    """Los días completos de 24 h entre dos momentos (RN-29): menos de un día es 0."""
    return (until - since) // _DAY


def custody_chain(
    owner_id: UUID, created_at: datetime, events: Sequence[CustodyEvent]
) -> list[CustodyStretch]:
    """Los tramos del objeto, del más reciente al más viejo.

    El primero es del dueño, desde que creó el objeto. Cada evento (en orden) cierra el
    tramo anterior y abre uno de quien lo recibió; el último queda sin fin.
    """
    stretches: list[CustodyStretch] = []
    holder_id, since = owner_id, created_at
    for event in events:
        stretches.append(CustodyStretch(holder_id, since, event.occurred_at))
        holder_id, since = event.to_user_id, event.occurred_at
    stretches.append(CustodyStretch(holder_id, since, None))
    return stretches[::-1]
