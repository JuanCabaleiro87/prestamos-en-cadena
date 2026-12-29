"""Punto de entrada de la API.

`create_app()` arma la app con toda su configuración global. La usan Uvicorn
(`uvicorn prestamos.main:create_app --factory`) y los tests, con settings propios.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI, status

from prestamos.adapters.http.auth import public_router as auth_public_router
from prestamos.adapters.http.auth import router as auth_router
from prestamos.adapters.http.dependencies import current_user
from prestamos.adapters.http.errors import error_responses, install_error_handlers
from prestamos.adapters.http.groups import router as groups_router
from prestamos.adapters.http.health import router as health_router
from prestamos.adapters.http.items import categories_router, group_items_router
from prestamos.adapters.http.items import router as items_router
from prestamos.adapters.http.memberships import group_router as memberships_group_router
from prestamos.adapters.http.memberships import invitations_router
from prestamos.adapters.http.rate_limit import general_rate_limit, install_rate_limiter
from prestamos.adapters.http.request_logging import RequestLoggingMiddleware
from prestamos.adapters.http.security_headers import SecurityHeadersMiddleware
from prestamos.adapters.http.transfers import item_return_router, item_transfers_router
from prestamos.adapters.http.transfers import router as transfers_router
from prestamos.adapters.persistence.database import create_engine, create_session_factory
from prestamos.adapters.security.passwords import Argon2PasswordHasher
from prestamos.config import Settings, get_settings
from prestamos.observability import configure_logging

API_PREFIX = "/api"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_format, settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        # Lo que está antes del yield corre al arrancar; lo que está después, al apagar.
        engine = create_engine(settings.database_url)
        app.state.session_factory = create_session_factory(engine)
        install_rate_limiter(app)
        yield
        await engine.dispose()

    app = FastAPI(
        title="Préstamos en cadena",
        summary="Préstamos de objetos dentro de grupos, con cadena de custodia.",
        version="0.1.0",
        lifespan=lifespan,
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=None,
    )
    app.state.settings = settings
    app.state.password_hasher = Argon2PasswordHasher()
    install_error_handlers(app)
    # Cada add_middleware envuelve a los anteriores: el último agregado es el más externo.
    app.add_middleware(SecurityHeadersMiddleware, docs_path=f"{API_PREFIX}/docs")
    app.add_middleware(RequestLoggingMiddleware)
    app.include_router(build_api_router(), prefix=API_PREFIX)
    return app


def build_api_router() -> APIRouter:
    """Todas las rutas de la API.

    - El health check va aparte, sin límite de requests, para que un monitor externo no
      consuma el cupo.
    - Todo lo demás pasa por el límite general (`limited`).
    - Las rutas públicas van en `public`. Todo lo demás va en `protected`, que exige sesión
      en cada una de sus rutas: un router nuevo se incluye ahí, salvo que sea público a
      propósito.
    """
    public = APIRouter()
    public.include_router(auth_public_router)

    protected = APIRouter(
        dependencies=[Depends(current_user)],
        responses=error_responses(
            {status.HTTP_401_UNAUTHORIZED: "Sin sesión, o la sesión venció."}
        ),
    )
    protected.include_router(auth_router)
    protected.include_router(groups_router)
    protected.include_router(memberships_group_router)
    protected.include_router(invitations_router)
    protected.include_router(categories_router)
    protected.include_router(items_router)
    protected.include_router(group_items_router)
    protected.include_router(item_transfers_router)
    protected.include_router(item_return_router)
    protected.include_router(transfers_router)

    limited = APIRouter(
        dependencies=[Depends(general_rate_limit)],
        responses=error_responses(
            {status.HTTP_429_TOO_MANY_REQUESTS: "Demasiadas solicitudes desde la misma IP."}
        ),
    )
    limited.include_router(public)
    limited.include_router(protected)

    api = APIRouter()
    api.include_router(health_router)
    api.include_router(limited)
    return api
