"""Rate limiting global por IP con slowapi.

El limitador se crea por app (no es global del módulo), así cada app de test tiene sus
propios contadores. El almacenamiento es en memoria: alcanza para una sola instancia.
"""

from collections.abc import Callable

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIASGIMiddleware
from slowapi.util import get_remote_address

RATE_LIMIT_MESSAGE = "Demasiadas solicitudes. Tomate un respiro y probá de nuevo en un rato."


async def rate_limit_exceeded_handler(_request: Request, _exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={"detail": RATE_LIMIT_MESSAGE},
    )


def install_rate_limiting(
    app: FastAPI,
    default_limit: str,
    exempt: list[Callable[..., object]],
) -> None:
    """Aplica `default_limit` a todas las rutas, salvo a los endpoints de `exempt`."""
    limiter = Limiter(key_func=get_remote_address, default_limits=[default_limit])
    for endpoint in exempt:
        # slowapi no tipa el decorador `exempt`.
        limiter.exempt(endpoint)  # pyright: ignore[reportUnknownMemberType]
    # slowapi busca el limitador en app.state.
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
    app.add_middleware(SlowAPIASGIMiddleware)
