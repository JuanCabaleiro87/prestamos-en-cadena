"""Casos de uso de los pedidos: pedir, aprobar, rechazar, cancelar y confirmar (RN-17 a RN-23a).

Toda operación que cambia un objeto o su pedido bloquea primero la fila del objeto y
recién después lee el pedido: así las operaciones simultáneas sobre un mismo objeto se
ordenan de a una, y siempre en el mismo orden, sin deadlocks (ver ADR 0006).
"""

from dataclasses import dataclass
from uuid import UUID, uuid7

from prestamos.domain.custody import CustodyEvent
from prestamos.domain.items import Item, ItemNotFoundError
from prestamos.domain.transfers import Transfer, TransferNotFoundError, request_transfer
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


async def approve_transfer(transfer: Transfer, user: User, *, ports: TransferPorts) -> Transfer:
    """Quien tiene el objeto, o el dueño cuando hace falta, aprueba el pedido (RN-20a).

    `transfer` llega ya autorizado (ver `get_involved_transfer`), pero la aprobación se
    aplica sobre el pedido releído con el lock: puede haber cambiado mientras tanto.
    """
    _, current = await _lock(transfer, ports)
    approved = current.approve(user.id, ports.clock.now())
    await ports.transfers.update(approved)
    return approved


async def reject_transfer(transfer: Transfer, user: User, *, ports: TransferPorts) -> Transfer:
    """El pedido se cae y el objeto queda como estaba, con quien lo tenía (RN-20)."""
    item, current = await _lock(transfer, ports)
    rejected = current.reject(user.id, ports.clock.now())
    await ports.transfers.update(rejected)
    await ports.items.update(item.end_transfer())
    return rejected


async def cancel_transfer(transfer: Transfer, user: User, *, ports: TransferPorts) -> Transfer:
    """El dueño, quien tiene el objeto o quien lo pidió cancelan el traspaso (RN-23a).

    El objeto vuelve a su estado anterior, con quien lo tenía, y la cadena no cambia.
    """
    item, current = await _lock(transfer, ports)
    cancelled = current.cancel(user.id, ports.clock.now())
    await ports.transfers.update(cancelled)
    await ports.items.update(item.end_transfer())
    return cancelled


async def confirm_transfer(transfer: Transfer, user: User, *, ports: TransferPorts) -> Transfer:
    """Quien pidió el objeto confirma que lo recibió: recién ahí cambia de mano (RN-22).

    El cambio queda en la cadena de custodia, de la que se deduce quién lo tiene ahora.
    """
    item, current = await _lock(transfer, ports)
    now = ports.clock.now()
    completed = current.confirm(user.id, now)
    await ports.transfers.update(completed)
    await ports.custody.add(
        CustodyEvent(
            id=uuid7(),
            item_id=item.id,
            transfer_id=completed.id,
            from_user_id=completed.holder_id,
            to_user_id=completed.requester_id,
            occurred_at=now,
        )
    )
    await ports.items.update(item.hand_over(completed.requester_id))
    return completed


async def _lock(transfer: Transfer, ports: TransferPorts) -> tuple[Item, Transfer]:
    """Bloquea el objeto y después el pedido, siempre en ese orden (ver ADR 0006).

    Devuelve los dos releídos. Mientras dura el traspaso el objeto no se puede eliminar
    (RN-11), así que encontrarlo es lo esperable.
    """
    item = await ports.items.get_for_update(transfer.item_id)
    current = await ports.transfers.get_for_update(transfer.id)
    if item is None or current is None:
        raise TransferNotFoundError
    return item, current
