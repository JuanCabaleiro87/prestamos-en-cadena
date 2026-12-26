"""Router de autenticación: registro, inicio y cierre de sesión, y usuario actual.

Los endpoints solo traducen HTTP: validan el cuerpo con Pydantic, llaman al caso de uso
y ponen la cookie. Las reglas viven en el dominio y en `application/auth.py`.
"""

from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from structlog.typing import FilteringBoundLogger

from prestamos.adapters.http.dependencies import AppSettings, Auth, CurrentUser
from prestamos.adapters.http.errors import error_responses
from prestamos.adapters.http.rate_limit import login_rate_limit, register_rate_limit
from prestamos.adapters.http.session_cookie import clear_session_cookie, set_session_cookie
from prestamos.application.auth import authenticate, open_session, register_user
from prestamos.domain.users import (
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    USERNAME_MAX_LENGTH,
    USERNAME_MIN_LENGTH,
    USERNAME_PATTERN,
    InvalidCredentialsError,
    User,
)

# Eventos `auth` con la acción y el usuario. Nunca la contraseña: llega como SecretStr y
# solo se abre para pasársela al caso de uso.
logger: FilteringBoundLogger = structlog.get_logger()

# Registro, login y logout no exigen sesión; el usuario actual sí.
public_router = APIRouter(prefix="/auth", tags=["autenticación"])
router = APIRouter(prefix="/auth", tags=["autenticación"])


class RegisterRequest(BaseModel):
    # Un campo de más (por ejemplo `role`) es un error, no algo que se ignora en silencio.
    model_config = ConfigDict(extra="forbid")

    username: str = Field(
        min_length=USERNAME_MIN_LENGTH,
        max_length=USERNAME_MAX_LENGTH,
        pattern=USERNAME_PATTERN,
        examples=["juan_99"],
    )
    # SecretStr se muestra como '**********' si alguien la imprime o la manda al log.
    password: SecretStr = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)


class LoginRequest(BaseModel):
    """Sin las reglas del registro: un usuario mal formado da 401 como cualquier otro error,
    para no dar pistas. Solo se limita el largo, para no hashear textos enormes."""

    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=1, max_length=USERNAME_MAX_LENGTH, examples=["juan_99"])
    password: SecretStr = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)


class UserResponse(BaseModel):
    """Los datos públicos de una cuenta: nunca la contraseña ni su hash."""

    id: UUID
    username: str

    @classmethod
    def from_user(cls, user: User) -> UserResponse:
        return cls(id=user.id, username=user.username)


@public_router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    summary="Crear una cuenta e iniciar sesión",
    dependencies=[Depends(register_rate_limit)],
    responses=error_responses(
        {
            status.HTTP_409_CONFLICT: "El usuario ya existe (sin distinguir mayúsculas).",
            status.HTTP_422_UNPROCESSABLE_CONTENT: "Usuario o contraseña con un formato inválido.",
        }
    ),
)
async def register(
    body: RegisterRequest,
    response: Response,
    auth: Auth,
) -> UserResponse:
    user = await register_user(
        body.username,
        body.password.get_secret_value(),
        users=auth.users,
        hasher=auth.hasher,
        clock=auth.clock,
    )
    token = open_session(user, tokens=auth.tokens, clock=auth.clock)
    set_session_cookie(response, token, secure=auth.settings.session_cookie_secure)
    logger.info("auth", action="registered", username=user.username)
    return UserResponse.from_user(user)


@public_router.post(
    "/login",
    summary="Iniciar sesión",
    dependencies=[Depends(login_rate_limit)],
    responses=error_responses(
        {
            status.HTTP_401_UNAUTHORIZED: "Usuario o contraseña incorrectos.",
            status.HTTP_422_UNPROCESSABLE_CONTENT: "Faltan datos o son demasiado largos.",
        }
    ),
)
async def login(body: LoginRequest, response: Response, auth: Auth) -> UserResponse:
    try:
        user = await authenticate(
            body.username, body.password.get_secret_value(), users=auth.users, hasher=auth.hasher
        )
    except InvalidCredentialsError:
        logger.info("auth", action="login_failed", username=body.username.lower())
        raise
    token = open_session(user, tokens=auth.tokens, clock=auth.clock)
    set_session_cookie(response, token, secure=auth.settings.session_cookie_secure)
    logger.info("auth", action="login_succeeded", username=user.username)
    return UserResponse.from_user(user)


@public_router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cerrar sesión",
    description="Borra la cookie de sesión. Es público: con la sesión vencida también sirve.",
)
async def logout(response: Response, settings: AppSettings) -> None:
    clear_session_cookie(response, secure=settings.session_cookie_secure)


@router.get("/me", summary="Usuario con la sesión iniciada")
async def me(user: CurrentUser) -> UserResponse:
    return UserResponse.from_user(user)
