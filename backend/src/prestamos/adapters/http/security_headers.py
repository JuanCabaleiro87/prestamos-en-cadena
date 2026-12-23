"""Middleware que agrega headers de seguridad a todas las respuestas.

Es un middleware ASGI puro: envuelve a la app y modifica el mensaje `http.response.start`
antes de enviarlo. Se evita `BaseHTTPMiddleware` de Starlette, que tiene problemas conocidos
con las respuestas en streaming y con el contexto de las tareas async.
"""

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

# La API solo devuelve JSON: no necesita cargar nada ni ser embebida en otra página.
API_CSP = "default-src 'none'; frame-ancestors 'none'"

# Swagger UI carga su JS y su CSS desde jsdelivr, inicializa con un <script> inline,
# usa el favicon de fastapi.tiangolo.com y pide el openapi.json a la propia API.
SWAGGER_CDN = "https://cdn.jsdelivr.net"
DOCS_CSP = (
    "default-src 'none'; "
    f"script-src {SWAGGER_CDN} 'unsafe-inline'; "
    f"style-src {SWAGGER_CDN}; "
    "img-src 'self' data: https://fastapi.tiangolo.com; "
    "connect-src 'self'; "
    "frame-ancestors 'none'"
)


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp, docs_path: str) -> None:
        self.app = app
        self.docs_path = docs_path

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        csp = DOCS_CSP if scope["path"] == self.docs_path else API_CSP

        async def send_with_security_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"
                headers["Referrer-Policy"] = "no-referrer"
                headers["Content-Security-Policy"] = csp
            await send(message)

        await self.app(scope, receive, send_with_security_headers)
