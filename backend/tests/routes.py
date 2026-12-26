"""Verificador de que las rutas de la API exigen sesión.

Lee el OpenAPI de la app en vez de recorrer sus routers: desde FastAPI 0.168, los routers
incluidos quedan anidados (no se aplanan en `app.routes`) y recorrerlos exige APIs privadas.
El OpenAPI es público y lista todas las operaciones. FastAPI marca con `security` cada una
que depende del esquema de la cookie de sesión, que solo usa `current_user`.

Limitación: no ve las rutas con `include_in_schema=False`. No hay ninguna, y una ruta así
tendría que justificarse en su revisión.
"""

from typing import cast

from fastapi import FastAPI

type Route = tuple[str, str]

HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}


def find_unprotected_routes(app: FastAPI, public_routes: set[Route]) -> list[Route]:
    """Las rutas (método, ruta) que no exigen sesión y no están en `public_routes`."""
    paths = cast(dict[str, dict[str, dict[str, object]]], app.openapi()["paths"])
    return sorted(
        (method.upper(), path)
        for path, operations in paths.items()
        for method, operation in operations.items()
        if method in HTTP_METHODS
        and not operation.get("security")
        and (method.upper(), path) not in public_routes
    )
