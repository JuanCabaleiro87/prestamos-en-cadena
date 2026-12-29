"""Puerto de los pedidos."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from prestamos.domain.transfers import Transfer


@dataclass(frozen=True)
class TransferView:
    """Un pedido con los nombres que se muestran junto a él."""

    transfer: Transfer
    item_name: str
    requester_username: str
    holder_username: str
    owner_username: str


class TransferRepository(Protocol):
    async def add(self, transfer: Transfer) -> None: ...

    async def update(self, transfer: Transfer) -> None: ...

    async def get(self, transfer_id: UUID) -> Transfer | None: ...

    async def get_for_update(self, transfer_id: UUID) -> Transfer | None:
        """El pedido bloqueado hasta el final de la transacción.

        Se llama después de bloquear su objeto: siempre en ese orden (ver ADR 0006).
        """
        ...

    async def get_view(self, transfer_id: UUID) -> TransferView | None: ...

    async def list_active_for(self, user_id: UUID) -> list[TransferView]:
        """Los pedidos en curso en los que participa `user_id`, del más nuevo al más viejo."""
        ...
