"""Caso de uso de la cadena de custodia: lo que ve el dueño de un objeto (RN-27, RN-29)."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from prestamos.domain.custody import custody_chain, days_between
from prestamos.domain.items import Item, ItemNotFoundError
from prestamos.ports.clock import Clock
from prestamos.ports.custody import CustodyRepository
from prestamos.ports.items import ItemRepository


@dataclass(frozen=True)
class StretchView:
    """Un tramo de la cadena con el nombre de quien tuvo el objeto y sus días."""

    holder_id: UUID
    holder_username: str
    since: datetime
    until: datetime | None
    days: int


async def view_custody_chain(
    item: Item, *, custody: CustodyRepository, items: ItemRepository, clock: Clock
) -> list[StretchView]:
    """Los tramos del objeto, del más reciente al más viejo, con sus días (RN-29).

    `item` llega autorizado: solo lo pide su dueño (RN-29a). Los días del tramo actual se
    cuentan hasta ahora, según el reloj de la app.
    """
    view = await items.get_view(item.id)
    if view is None:
        raise ItemNotFoundError
    entries = await custody.list_for_item(item.id)
    names = {item.owner_id: view.owner_username}
    names.update({entry.event.to_user_id: entry.to_username for entry in entries})
    now = clock.now()
    return [
        StretchView(
            holder_id=stretch.holder_id,
            holder_username=names[stretch.holder_id],
            since=stretch.since,
            until=stretch.until,
            days=days_between(stretch.since, stretch.until or now),
        )
        for stretch in custody_chain(
            item.owner_id, item.created_at, [entry.event for entry in entries]
        )
    ]
