"""Traducción de errores a respuestas HTTP, en un solo lugar.

Los casos de uso lanzan errores de dominio sin saber nada de HTTP. Acá se decide qué código
de respuesta le corresponde a cada uno: los próximos cambios suman filas a la tabla en vez
de poner `try/except` en cada router.
"""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from prestamos.domain.errors import DomainError
from prestamos.domain.groups import (
    AdminCannotLeaveError,
    GroupNotFoundError,
    InvalidGroupDescriptionError,
    InvalidGroupNameError,
    MemberHasItemsInPlayError,
    MemberNotFoundError,
    NotGroupAdminError,
)
from prestamos.domain.invitations import (
    AlreadyInvitedError,
    AlreadyMemberError,
    InvitationNotFoundError,
    InvitationNotPendingError,
    SearchTextTooShortError,
)
from prestamos.domain.items import (
    AlreadyHoldingItemError,
    InvalidImageUrlError,
    InvalidItemDescriptionError,
    InvalidItemNameError,
    ItemAlreadyRequestedError,
    ItemNotFoundError,
    ItemNotInTransferError,
    ItemNotWithOwnerError,
    ItemReclaimedError,
    NotItemHolderError,
    NotItemOwnerError,
    OwnItemRequestError,
    UnknownCategoryError,
)
from prestamos.domain.transfers import (
    ItemAlreadyReclaimedError,
    ItemReturningError,
    NotTransferParticipantActionError,
    TransferAlreadyAnsweredError,
    TransferClosedError,
    TransferNotApprovedError,
    TransferNotFoundError,
    TransferNotPendingError,
)
from prestamos.domain.users import (
    InvalidCredentialsError,
    InvalidPasswordError,
    InvalidUsernameError,
    UsernameTakenError,
    UserNotFoundError,
)


class ErrorResponse(BaseModel):
    """Error con un mensaje para mostrar, en español."""

    detail: str


class ValidationErrorItem(BaseModel):
    """Un campo inválido: dónde está (como `["body", "username"]`), qué pasó y de qué tipo."""

    loc: list[str | int]
    msg: str
    type: str


class ValidationErrorResponse(BaseModel):
    detail: list[ValidationErrorItem]


def error_responses(descriptions: dict[int, str]) -> dict[int | str, dict[str, object]]:
    """Documenta en el OpenAPI las respuestas de error de una ruta o de un router.

    Recibe código → descripción. El 422 usa el modelo de validación; el resto, `ErrorResponse`.
    """
    return {
        code: {
            "model": ValidationErrorResponse
            if code == status.HTTP_422_UNPROCESSABLE_CONTENT
            else ErrorResponse,
            "description": description,
        }
        for code, description in descriptions.items()
    }


STATUS_BY_ERROR: dict[type[DomainError], int] = {
    InvalidUsernameError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidPasswordError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    UsernameTakenError: status.HTTP_409_CONFLICT,
    InvalidCredentialsError: status.HTTP_401_UNAUTHORIZED,
    UserNotFoundError: status.HTTP_404_NOT_FOUND,
    # Grupos y membresías
    InvalidGroupNameError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidGroupDescriptionError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    SearchTextTooShortError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    GroupNotFoundError: status.HTTP_404_NOT_FOUND,
    MemberNotFoundError: status.HTTP_404_NOT_FOUND,
    InvitationNotFoundError: status.HTTP_404_NOT_FOUND,
    NotGroupAdminError: status.HTTP_403_FORBIDDEN,
    AlreadyMemberError: status.HTTP_409_CONFLICT,
    AlreadyInvitedError: status.HTTP_409_CONFLICT,
    InvitationNotPendingError: status.HTTP_409_CONFLICT,
    AdminCannotLeaveError: status.HTTP_409_CONFLICT,
    MemberHasItemsInPlayError: status.HTTP_409_CONFLICT,
    # Objetos
    InvalidItemNameError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidItemDescriptionError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    InvalidImageUrlError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    UnknownCategoryError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    ItemNotFoundError: status.HTTP_404_NOT_FOUND,
    NotItemOwnerError: status.HTTP_403_FORBIDDEN,
    ItemNotWithOwnerError: status.HTTP_409_CONFLICT,
    # Pedidos
    OwnItemRequestError: status.HTTP_409_CONFLICT,
    AlreadyHoldingItemError: status.HTTP_409_CONFLICT,
    ItemAlreadyRequestedError: status.HTTP_409_CONFLICT,
    ItemNotInTransferError: status.HTTP_409_CONFLICT,
    ItemReclaimedError: status.HTTP_409_CONFLICT,
    NotItemHolderError: status.HTTP_403_FORBIDDEN,
    ItemAlreadyReclaimedError: status.HTTP_409_CONFLICT,
    ItemReturningError: status.HTTP_409_CONFLICT,
    TransferNotFoundError: status.HTTP_404_NOT_FOUND,
    NotTransferParticipantActionError: status.HTTP_403_FORBIDDEN,
    TransferAlreadyAnsweredError: status.HTTP_409_CONFLICT,
    TransferNotPendingError: status.HTTP_409_CONFLICT,
    TransferNotApprovedError: status.HTTP_409_CONFLICT,
    TransferClosedError: status.HTTP_409_CONFLICT,
}

# Un error de dominio sin fila en la tabla es una regla de negocio que rechaza el pedido.
DEFAULT_DOMAIN_STATUS = status.HTTP_400_BAD_REQUEST


def status_for(error: DomainError) -> int:
    """El código del error o, si no tiene fila propia, el de su clase padre más cercana."""
    for error_type in type(error).__mro__:
        if error_type in STATUS_BY_ERROR:
            return STATUS_BY_ERROR[error_type]
    return DEFAULT_DOMAIN_STATUS


async def domain_error_handler(_request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, DomainError)  # noqa: S101 FastAPI solo lo llama con DomainError
    return JSONResponse(status_code=status_for(error), content={"detail": error.message})


async def validation_error_handler(_request: Request, error: Exception) -> JSONResponse:
    """El 422 de FastAPI, pero sin `input` ni `ctx`.

    El 422 estándar repite el valor recibido en cada campo inválido, y entre ellos puede
    estar la contraseña. Acá solo queda dónde está el error, de qué tipo es y el mensaje.
    """
    assert isinstance(error, RequestValidationError)  # noqa: S101 ídem: solo con ese tipo
    detail = [
        {"loc": item["loc"], "msg": item["msg"], "type": item["type"]} for item in error.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": detail}
    )


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, domain_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
