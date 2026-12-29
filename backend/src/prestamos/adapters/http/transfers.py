"""Endpoints de los pedidos: pedir un objeto, responder, confirmar y cancelar.

Cada acción tiene su propio endpoint (no un `PATCH` con el estado nuevo), así cada una
documenta sus errores y el cliente generado tiene una función por acción.
"""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, status
from pydantic import BaseModel

from prestamos.adapters.http.dependencies import (
    CurrentUser,
    InvolvedTransfer,
    Transfers,
    TransfersPorts,
    VisibleItem,
)
from prestamos.adapters.http.errors import error_responses
from prestamos.application.transfers import (
    approve_transfer,
    cancel_transfer,
    confirm_transfer,
    list_my_transfers,
    reject_transfer,
    request_item,
    return_item_to_owner,
    view_transfer,
)
from prestamos.domain.transfers import TransferAction, TransferKind, TransferStatus
from prestamos.domain.users import User
from prestamos.ports.transfers import TransferView

item_transfers_router = APIRouter(prefix="/items/{item_id}/transfers", tags=["pedidos"])
item_return_router = APIRouter(prefix="/items/{item_id}", tags=["pedidos"])
router = APIRouter(prefix="/transfers", tags=["pedidos"])

ITEM_NOT_FOUND = {status.HTTP_404_NOT_FOUND: "El objeto no existe, o no sos miembro de su grupo."}
TRANSFER_NOT_FOUND = {status.HTTP_404_NOT_FOUND: "El pedido no existe, o no participás de él."}
NOT_YOURS = {
    **TRANSFER_NOT_FOUND,
    status.HTTP_403_FORBIDDEN: "Participás del pedido, pero esa acción no te corresponde.",
}
NOT_NOW = {status.HTTP_409_CONFLICT: "El pedido no está en el momento de esa acción."}
NOT_REQUESTABLE = {
    status.HTTP_409_CONFLICT: "El objeto es tuyo, ya lo tenés o ya tiene un pedido en curso."
}


class PersonResponse(BaseModel):
    id: UUID
    username: str


class TransferItemResponse(BaseModel):
    id: UUID
    name: str


class TransferResponse(BaseModel):
    """Un pedido con su objeto, sus tres participantes y lo que puede hacer quien pregunta.

    `kind` dice si es un pedido o una devolución al dueño (RN-25). `requester` es quien
    va a recibir el objeto: en una devolución, el dueño.

    `actions` sale del dominio: la interfaz dibuja un botón por cada una, sin repetir las
    reglas de quién puede hacer qué y cuándo.
    """

    id: UUID
    kind: TransferKind
    item: TransferItemResponse
    requester: PersonResponse
    holder: PersonResponse
    owner: PersonResponse
    status: TransferStatus
    needs_owner_approval: bool
    holder_approved: bool
    owner_approved: bool
    created_at: datetime
    actions: list[TransferAction]

    @classmethod
    def from_view(cls, view: TransferView, user: User) -> TransferResponse:
        transfer = view.transfer
        return cls(
            id=transfer.id,
            kind=transfer.kind,
            item=TransferItemResponse(id=transfer.item_id, name=view.item_name),
            requester=PersonResponse(id=transfer.requester_id, username=view.requester_username),
            holder=PersonResponse(id=transfer.holder_id, username=view.holder_username),
            owner=PersonResponse(id=transfer.owner_id, username=view.owner_username),
            status=transfer.status,
            needs_owner_approval=transfer.needs_owner_approval,
            holder_approved=transfer.holder_approved_at is not None,
            owner_approved=transfer.owner_approved_at is not None,
            created_at=transfer.created_at,
            actions=list(transfer.actions_for(user.id)),
        )


@item_transfers_router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Pedir un objeto",
    responses=error_responses({**ITEM_NOT_FOUND, **NOT_REQUESTABLE}),
)
async def request(item_id: UUID, user: CurrentUser, ports: TransfersPorts) -> TransferResponse:
    """El pedido le llega a quien tiene el objeto, y el objeto pasa a en traspaso (RN-19a)."""
    transfer = await request_item(item_id, user, ports=ports)
    view = await view_transfer(transfer, transfers=ports.transfers)
    return TransferResponse.from_view(view, user)


@item_return_router.post(
    "/return",
    status_code=status.HTTP_201_CREATED,
    summary="Devolver un objeto a su dueño",
    responses=error_responses(
        {
            **ITEM_NOT_FOUND,
            status.HTTP_403_FORBIDDEN: "Lo ves, pero no lo tenés vos.",
            status.HTTP_409_CONFLICT: "Ya lo tiene su dueño, o ya está volviendo.",
        }
    ),
)
async def return_to_owner(
    item: VisibleItem, user: CurrentUser, ports: TransfersPorts
) -> TransferResponse:
    """Quien lo tiene se lo devuelve al dueño, venga de donde venga (RN-25). Si tenía un
    pedido en curso, se cancela. Queda en traspaso hasta que el dueño confirma (RN-26)."""
    returning = await return_item_to_owner(item, user, ports=ports)
    view = await view_transfer(returning, transfers=ports.transfers)
    return TransferResponse.from_view(view, user)


@router.get("", summary="Mis traspasos en curso")
async def list_mine(user: CurrentUser, transfers: Transfers) -> list[TransferResponse]:
    """Los pedidos pendientes y aprobados en los que participás, del más nuevo al más viejo."""
    views = await list_my_transfers(user, transfers=transfers)
    return [TransferResponse.from_view(view, user) for view in views]


@router.get(
    "/{transfer_id}", summary="Ver un pedido", responses=error_responses(TRANSFER_NOT_FOUND)
)
async def get(
    transfer: InvolvedTransfer, user: CurrentUser, transfers: Transfers
) -> TransferResponse:
    """Lo ven quien lo pidió, quien tiene el objeto y su dueño."""
    return TransferResponse.from_view(await view_transfer(transfer, transfers=transfers), user)


ACTION_ERRORS = error_responses({**NOT_YOURS, **NOT_NOW})


@router.post("/{transfer_id}/approve", summary="Aprobar un pedido", responses=ACTION_ERRORS)
async def approve(
    transfer: InvolvedTransfer, user: CurrentUser, ports: TransfersPorts
) -> TransferResponse:
    """Quien tiene el objeto, y el dueño cuando hace falta (RN-20). Con todas las
    aprobaciones, el pedido queda esperando la entrega."""
    approved = await approve_transfer(transfer, user, ports=ports)
    return TransferResponse.from_view(
        await view_transfer(approved, transfers=ports.transfers), user
    )


@router.post("/{transfer_id}/reject", summary="Rechazar un pedido", responses=ACTION_ERRORS)
async def reject(
    transfer: InvolvedTransfer, user: CurrentUser, ports: TransfersPorts
) -> TransferResponse:
    """Quien todavía no aprobó. El objeto queda como estaba, con quien lo tenía."""
    rejected = await reject_transfer(transfer, user, ports=ports)
    return TransferResponse.from_view(
        await view_transfer(rejected, transfers=ports.transfers), user
    )


@router.post(
    "/{transfer_id}/confirm", summary="Confirmar que recibí el objeto", responses=ACTION_ERRORS
)
async def confirm(
    transfer: InvolvedTransfer, user: CurrentUser, ports: TransfersPorts
) -> TransferResponse:
    """Quien lo pidió, con el pedido aprobado. Recién ahí cambia de mano (RN-22)."""
    completed = await confirm_transfer(transfer, user, ports=ports)
    return TransferResponse.from_view(
        await view_transfer(completed, transfers=ports.transfers), user
    )


@router.post("/{transfer_id}/cancel", summary="Cancelar un traspaso", responses=ACTION_ERRORS)
async def cancel(
    transfer: InvolvedTransfer, user: CurrentUser, ports: TransfersPorts
) -> TransferResponse:
    """Cualquiera de los tres, mientras siga en curso. El objeto vuelve a como estaba."""
    cancelled = await cancel_transfer(transfer, user, ports=ports)
    return TransferResponse.from_view(
        await view_transfer(cancelled, transfers=ports.transfers), user
    )
