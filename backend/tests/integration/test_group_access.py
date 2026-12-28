"""Dependencias de autorización por grupo: `MemberGroup` y `AdminGroup` (RN-02).

Se prueban con rutas registradas solo en estos tests, para no depender de los endpoints.
"""

from uuid import uuid7

import pytest
from fastapi import APIRouter, FastAPI, status
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from prestamos.adapters.http.dependencies import AdminGroup, MemberGroup
from prestamos.adapters.persistence.groups import SqlAlchemyGroupRepository
from prestamos.domain.groups import Group, Membership
from tests.fakes import NOW
from tests.integration.people import Person, SignUp

probe_router = APIRouter()


@probe_router.get("/probe-groups/{group_id}/member")
async def as_member(group: MemberGroup) -> dict[str, str]:
    return {"id": str(group.id)}


@probe_router.get("/probe-groups/{group_id}/admin")
async def as_admin(group: AdminGroup) -> dict[str, str]:
    return {"id": str(group.id)}


@pytest.fixture(autouse=True)
def app_with_probe(app: FastAPI) -> FastAPI:
    app.include_router(probe_router, prefix="/api")
    return app


@pytest.fixture
async def people(sign_up: SignUp) -> dict[str, Person]:
    return {name: await sign_up(name) for name in ("mati", "lucia", "pedro")}


@pytest.fixture
async def workshop(engine: AsyncEngine, people: dict[str, Person]) -> Group:
    """Grupo de mati, con lucia como miembro común y pedro afuera."""
    group = Group(
        id=uuid7(), name="Taller", description=None, admin_id=people["mati"].id, created_at=NOW
    )
    async with AsyncSession(engine) as session, session.begin():
        groups = SqlAlchemyGroupRepository(session)
        await groups.add(group)
        for name in ("mati", "lucia"):
            await groups.add_member(
                Membership(group_id=group.id, user_id=people[name].id, joined_at=NOW)
            )
    return group


@pytest.mark.parametrize(
    ("name", "role"), [("mati", "member"), ("mati", "admin"), ("lucia", "member")]
)
async def test_allowed(people: dict[str, Person], workshop: Group, name: str, role: str) -> None:
    response = await people[name].client.get(f"/api/probe-groups/{workshop.id}/{role}")

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"id": str(workshop.id)}


@pytest.mark.parametrize("role", ["member", "admin"])
async def test_outsider_and_missing_group_look_the_same(
    people: dict[str, Person], workshop: Group, role: str
) -> None:
    pedro = people["pedro"].client
    outsider = await pedro.get(f"/api/probe-groups/{workshop.id}/{role}")
    missing = await pedro.get(f"/api/probe-groups/{uuid7()}/{role}")

    assert outsider.status_code == missing.status_code == status.HTTP_404_NOT_FOUND
    assert outsider.json() == missing.json() == {"detail": "Ese grupo no existe (o no sos parte)."}


async def test_common_member_cannot_manage(people: dict[str, Person], workshop: Group) -> None:
    response = await people["lucia"].client.get(f"/api/probe-groups/{workshop.id}/admin")

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert response.json() == {"detail": "Solo el administrador del grupo puede hacer eso."}


async def test_removed_member_no_longer_sees_the_group(
    engine: AsyncEngine, people: dict[str, Person], workshop: Group
) -> None:
    async with AsyncSession(engine) as session, session.begin():
        await SqlAlchemyGroupRepository(session).remove_member(workshop.id, people["lucia"].id)

    response = await people["lucia"].client.get(f"/api/probe-groups/{workshop.id}/member")

    assert response.status_code == status.HTTP_404_NOT_FOUND
