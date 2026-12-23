"""Toda ruta exige sesión salvo las públicas, y una ruta nueva nace protegida."""

from fastapi import APIRouter, FastAPI, status
from httpx import AsyncClient

from tests.routes import find_unprotected_routes

# Las únicas rutas que se pueden usar sin sesión. Agregar una acá es una decisión explícita.
PUBLIC_ROUTES = {
    ("GET", "/api/health"),
    ("POST", "/api/auth/register"),
    ("POST", "/api/auth/login"),
    ("POST", "/api/auth/logout"),
}


def test_every_route_requires_a_session_except_the_public_ones(app: FastAPI) -> None:
    assert find_unprotected_routes(app, PUBLIC_ROUTES) == []


def test_a_new_open_route_is_detected(app: FastAPI) -> None:
    """Control del verificador: una ruta abierta que no está en la lista tiene que aparecer."""
    open_router = APIRouter()

    @open_router.get("/olvidada")
    async def forgotten() -> None: ...

    app.include_router(open_router, prefix="/api")

    assert find_unprotected_routes(app, PUBLIC_ROUTES) == [("GET", "/api/olvidada")]


async def test_public_route_works_without_a_session(client: AsyncClient) -> None:
    assert (await client.get("/api/health")).status_code == status.HTTP_200_OK


async def test_protected_route_without_a_session(client: AsyncClient) -> None:
    response = await client.get("/api/auth/me")

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json() == {"detail": "Iniciá sesión para seguir."}
