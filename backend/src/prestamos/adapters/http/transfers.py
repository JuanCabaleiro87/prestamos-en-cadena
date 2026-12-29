"""Endpoints de los pedidos: pedir un objeto, responder, confirmar y cancelar.

Cada acción tiene su propio endpoint (no un `PATCH` con el estado nuevo), así cada una
documenta sus errores y el cliente generado tiene una función por acción.
"""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, status
from pydantic import BaseModel

from prestamos.adapters.http.dependencies import CurrentUser, TransfersPorts
from prestamos.adapters.http.errors import error_responses
from prestamos.application.transfers import request_item, view_transfer
from prestamos.domain.transfers import TransferAction, TransferStatus
from prestamos.domain.users import User
from prestamos.ports.transfers import TransferView

item_transfers_router = APIRouter(prefix="/items/{item_id}/transfers", tags=["pedidos"])
router = APIRouter(prefix="/transfers", tags=["pedidos"])

ITEM_NOT_FOUND = {status.HTTP_404_NOT_FOUND: "El objeto no existe, o no sos miembro de su grupo."}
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

    `actions` sale del dominio: la interfaz dibuja un botón por cada una, sin repetir las
    reglas de quién puede hacer qué y cuándo.
    """

    id: UUID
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
