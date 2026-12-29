"""Casos de uso de los pedidos: pedir, aprobar, rechazar, cancelar y confirmar (RN-17 a RN-23a).

Toda operación que cambia un objeto o su pedido bloquea primero la fila del objeto y
recién después lee el pedido: así las operaciones simultáneas sobre un mismo objeto se
ordenan de a una, y siempre en el mismo orden, sin deadlocks (ver ADR 0006).
"""

from dataclasses import dataclass
from uuid import UUID, uuid7

from prestamos.domain.items import ItemNotFoundError
from prestamos.domain.transfers import Transfer, request_transfer
from prestamos.domain.users import User
from prestamos.ports.clock import Clock
from prestamos.ports.custody import CustodyRepository
from prestamos.ports.groups import GroupRepository
from prestamos.ports.items import ItemRepository
from prestamos.ports.transfers import TransferRepository


@dataclass(frozen=True)
class TransferPorts:
    """Los puertos que usan los casos de uso de pedidos, en un solo parámetro."""

    items: ItemRepository
    transfers: TransferRepository
    custody: CustodyRepository
    groups: GroupRepository
    clock: Clock


async def request_item(item_id: UUID, requester: User, *, ports: TransferPorts) -> Transfer:
    """`requester` pide el objeto: el pedido va a quien lo tiene (RN-19, RN-19a).

    Solo lo piden los miembros del grupo del objeto (RN-17): para los demás, el objeto
    no existe. La visibilidad se verifica sobre el objeto ya bloqueado, y la membresía
    con un bloqueo compartido, así salir del grupo o eliminar el objeto a la vez no
    deja un pedido colgado.
    """
    item = await ports.items.get_for_update(item_id)
    if (
        item is None
        or item.group_id is None
        or await ports.groups.get_membership_for_share(item.group_id, requester.id) is None
    ):
        raise ItemNotFoundError
    in_transfer, transfer = request_transfer(
        item, requester.id, transfer_id=uuid7(), now=ports.clock.now()
    )
    await ports.transfers.add(transfer)
    await ports.items.update(in_transfer)
    return transfer
