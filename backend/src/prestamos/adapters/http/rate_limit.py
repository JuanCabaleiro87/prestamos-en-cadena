"""Límites de requests por IP, como dependencias de FastAPI sobre la librería `limits`.

Hay un límite general para toda la API (salvo el health check) y límites propios para el
login y el registro, cada uno con su contador. Se usan dependencias y no un middleware
porque desde FastAPI 0.168 los routers incluidos quedan anidados, y un middleware que busca
el endpoint en `app.routes` (como el de slowapi) no los encuentra.

El limitador se crea por app en el lifespan (la versión async de `limits` necesita el event
loop andando), así cada app de test tiene sus propios contadores. El almacenamiento es en
memoria: alcanza para una sola instancia.
"""

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, HTTPException, Request, status
from limits import parse
from limits.aio.storage import MemoryStorage
from limits.aio.strategies import MovingWindowRateLimiter

from prestamos.config import Settings

RATE_LIMIT_MESSAGE = "Demasiadas solicitudes. Tomate un respiro y probá de nuevo en un rato."

type RateLimitDependency = Callable[[Request], Awaitable[None]]


def install_rate_limiter(app: FastAPI) -> None:
    """Crea el limitador de la app. Se llama desde el lifespan."""
    app.state.rate_limiter = MovingWindowRateLimiter(MemoryStorage())


def rate_limit(name: str, limit_of: Callable[[Settings], str]) -> RateLimitDependency:
    """Arma una dependencia que cuenta los requests de cada IP bajo `name`.

    `limit_of` saca el límite de la configuración (por ejemplo, `"5/minute"`), así cada app
    de test puede usar el suyo.
    """

    async def check_rate_limit(request: Request) -> None:
        limiter: MovingWindowRateLimiter = request.app.state.rate_limiter
        settings: Settings = request.app.state.settings
        # Detrás de Next, Uvicorn toma la IP de X-Forwarded-For (solo si viene de 127.0.0.1).
        client_ip = request.client.host if request.client else "desconocida"
        if not await limiter.hit(parse(limit_of(settings)), name, client_ip):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=RATE_LIMIT_MESSAGE
            )

    return check_rate_limit


general_rate_limit = rate_limit("general", lambda settings: settings.rate_limit_default)
login_rate_limit = rate_limit("login", lambda settings: settings.auth_rate_limit)
register_rate_limit = rate_limit("register", lambda settings: settings.auth_rate_limit)
