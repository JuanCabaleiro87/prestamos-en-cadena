"""Router del health check."""

from typing import Literal

from fastapi import APIRouter, Response, status
from pydantic import BaseModel

from prestamos.adapters.http.dependencies import DbSession
from prestamos.adapters.persistence.health import database_is_reachable

router = APIRouter(tags=["salud"])

type CheckStatus = Literal["ok", "error"]


class HealthResponse(BaseModel):
    status: CheckStatus
    database: CheckStatus


@router.get(
    "/health",
    summary="Estado del servicio y de la base (cambiado sin regenerar)",
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": HealthResponse}},
)
async def health(
    response: Response,
    session: DbSession,
) -> HealthResponse:
    if await database_is_reachable(session):
        return HealthResponse(status="ok", database="ok")
    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthResponse(status="error", database="error")
