"""Puerto de la cadena de custodia."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from prestamos.domain.custody import CustodyEvent


@dataclass(frozen=True)
class CustodyEntry:
    """Un evento con el nombre de quien recibió el objeto, para mostrarlo."""

    event: CustodyEvent
    to_username: str


class CustodyRepository(Protocol):
    """Agrega y lee eventos: el historial es inmutable (RN-28), no hay forma de editarlo."""

    async def add(self, event: CustodyEvent) -> None: ...

    async def list_for_item(self, item_id: UUID) -> list[CustodyEntry]:
        """Los eventos del objeto, del más viejo al más nuevo."""
        ...
