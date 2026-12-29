"""Puerto de la cadena de custodia."""

from typing import Protocol

from prestamos.domain.custody import CustodyEvent


class CustodyRepository(Protocol):
    """Solo agrega eventos: el historial es inmutable (RN-28), no hay forma de editarlo."""

    async def add(self, event: CustodyEvent) -> None: ...
