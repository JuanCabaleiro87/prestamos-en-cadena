"""Fixtures de los tests de integración, que usan la base de tests real.

Antes del primer test se aplican las migraciones de Alembic a la base de tests, y después
de cada test se vacían las tablas, así ningún test depende de lo que dejó otro. Las tablas
que carga una migración (el seed) no se vacían.
"""

import asyncio
from collections.abc import AsyncIterator
from contextlib import AsyncExitStack
from pathlib import Path
from uuid import UUID

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI, status
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from prestamos.adapters.http.dependencies import get_password_hasher
from prestamos.adapters.persistence.database import create_engine
from prestamos.adapters.persistence.models import Base
from prestamos.config import Settings
from prestamos.main import create_app
from tests.integration.auth_helpers import FAST_HASHER, register
from tests.integration.people import Circle, Person, SignUp, create_group, join

MIGRATIONS_DIR = Path(__file__).parents[2] / "migrations"

# Tablas que llena una migración y ningún caso de uso modifica: se dejan como están.
SEED_TABLES = frozenset({"categories"})


def alembic_config(database_url: str) -> Config:
    """Config de Alembic sin `alembic.ini`, para que no reconfigure el logging de los tests."""
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_DIR))
    config.set_main_option("sqlalchemy.url", database_url)
    return config


@pytest.fixture(scope="session", autouse=True)
async def migrated_database(test_settings: Settings) -> None:
    # El env.py de Alembic usa su propio asyncio.run, que no puede correr dentro del event
    # loop de los tests: por eso se ejecuta en otro hilo.
    await asyncio.to_thread(command.upgrade, alembic_config(test_settings.database_url), "head")


@pytest.fixture
def app(test_settings: Settings) -> FastAPI:
    """La app de siempre, con el hasher rápido."""
    app = create_app(test_settings)
    app.dependency_overrides[get_password_hasher] = lambda: FAST_HASHER
    return app


@pytest.fixture(scope="session")
async def engine(test_settings: Settings) -> AsyncIterator[AsyncEngine]:
    engine = create_engine(test_settings.database_url)
    yield engine
    await engine.dispose()


@pytest.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Una sesión con su transacción, como la de un request; se confirma al terminar."""
    async with AsyncSession(engine, expire_on_commit=False) as session, session.begin():
        yield session


@pytest.fixture(autouse=True)
async def empty_tables(engine: AsyncEngine) -> AsyncIterator[None]:
    yield
    tables = ", ".join(
        f'"{table.name}"' for table in Base.metadata.sorted_tables if table.name not in SEED_TABLES
    )
    if tables:
        async with engine.begin() as connection:
            await connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


@pytest.fixture
async def sign_up(app: FastAPI, client: AsyncClient) -> AsyncIterator[SignUp]:
    """Registra usuarios, cada uno con su propio cliente y su cookie de sesión.

    Pide `client` para que el lifespan de la app ya esté corriendo: los demás clientes
    comparten el engine y el limitador que dejó en `app.state`.
    """
    async with AsyncExitStack() as stack:

        async def sign_up(username: str) -> Person:
            person_client = await stack.enter_async_context(
                AsyncClient(transport=ASGITransport(app=app), base_url=str(client.base_url))
            )
            response = await register(person_client, username)
            assert response.status_code == status.HTTP_201_CREATED
            return Person(id=UUID(response.json()["id"]), username=username, client=person_client)

        yield sign_up


@pytest.fixture
async def circle(sign_up: SignUp, engine: AsyncEngine) -> Circle:
    lucia, mati, ana = [await sign_up(name) for name in ("lucia", "mati", "ana")]
    group_id = await create_group(lucia, "Juegos")
    for member in (mati, ana):
        await join(engine, group_id, member)
    return Circle(group_id, lucia, mati, ana)
