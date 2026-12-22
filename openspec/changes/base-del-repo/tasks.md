# Tasks

## 1. Raíz del monorepo

- [x] 1.1 Crear el `justfile` con las recetas `install`, `fmt`, `fmt-check`, `lint`, `typecheck`, `test`, `check` y `db-up`, cada una delegando en sus variantes `backend-*` y `frontend-*` (vacías hasta que existan los paquetes), con PowerShell como shell de `just` en Windows y recetas de un solo comando. Verificar con `just --list`.
- [x] 1.2 Escribir `docs/adr/0001-backend-async.md`, `0002-orquestador-just.md` y `0003-chequeador-de-tipos-pyright.md`.

## 2. Backend

- [x] 2.1 Crear el proyecto con `uv init --package backend` (paquete `prestamos`, layout `src/`), fijar Python 3.15 en `.python-version` y armar las carpetas `domain`, `application`, `ports`, `adapters/http` y `adapters/persistence`. Verificar con `uv run python -c "import prestamos"`.
- [x] 2.2 Instalar las dependencias del stack (FastAPI, Uvicorn, SQLAlchemy con asyncio, asyncpg, Alembic, pydantic-settings, PyJWT, argon2-cffi, slowapi y structlog) y las de desarrollo (pytest, pytest-asyncio, httpx, Faker, factory_boy, Ruff y pyright). Verificar que `uv sync --locked` instala todo en Windows con Python 3.15; si falta algún wheel, aplicar el plan de riesgos del diseño.
- [x] 2.3 Configurar Ruff (reglas del diseño) y pyright en modo strict en `pyproject.toml`, y agregar las recetas `backend-fmt`, `backend-fmt-check`, `backend-lint`, `backend-typecheck` y `backend-test`. Verificar que un error de tipos introducido a propósito hace fallar `just typecheck`.
- [x] 2.4 TDD: escribir el test de arquitectura de capas (`tests/architecture/`) con un caso que verifique que detecta un import prohibido, y verificar que falla.
- [x] 2.5 Implementar el test de arquitectura y verificar que pasa sobre el código real.

## 3. Base de datos y configuración

- [x] 3.1 Crear `docker-compose.yml` con la última imagen estable de PostgreSQL, el script de init que crea `prestamos_test` y `.env.example` (raíz y backend). Verificar con `just db-up` que existen `prestamos` y `prestamos_test`.
- [x] 3.2 Crear `Settings` con pydantic-settings, el engine async y la dependencia de sesión, e inicializar Alembic con la plantilla async leyendo la URL desde `Settings`. Verificar con `uv run alembic current` contra la base de desarrollo.
- [x] 3.3 Crear `tests/conftest.py` con la app de tests sobre `DATABASE_URL_TEST`, que falla si la variable no está definida. Verificar que `git status` no muestra los `.env` creados a partir de los ejemplos.

## 4. Health check y protecciones de la API

- [x] 4.1 TDD: escribir los tests de `GET /api/health` (200 con la base disponible y 503 sin detalles con la verificación reemplazada por una que falla) y verificar que fallan.
- [x] 4.2 Implementar `create_app()`, el prefijo `/api`, el lifespan con el engine y el endpoint de health, y verificar que pasan los tests de 4.1.
- [x] 4.3 TDD: escribir los tests de headers de seguridad (en el health check y en un 404) y verificar que fallan.
- [x] 4.4 Implementar el middleware de headers de seguridad, con la CSP de `/api/docs`, y verificar que pasan los tests de 4.3.
- [x] 4.5 TDD: escribir el test de rate limiting (app con límite `2/minute`, tercer request con 429, health exento) y verificar que falla.
- [x] 4.6 Configurar slowapi con `RATE_LIMIT_DEFAULT` y verificar que pasa el test de 4.5.
- [x] 4.7 TDD: escribir el test del log de request (evento con método, ruta, código y duración, sin cookies ni `Authorization`) y verificar que falla.
- [x] 4.8 Configurar structlog y el middleware de logging, y verificar que pasa el test de 4.7.
- [ ] 4.9 Escribir el test de `/api/openapi.json` (incluye `/api/health`), verificar `/api/docs` en el navegador con `just dev-backend` y agregar esa receta.

## 5. Frontend

- [x] 5.1 Generar el esqueleto con `create-next-app` (TypeScript, App Router, Tailwind, ESLint, `src/`, React Compiler), borrar lo que sobra y fijar Node 26 en `frontend/.nvmrc`. Verificar que `pnpm build` compila.
- [x] 5.2 Instalar TanStack Query, React Hook Form, `@hookform/resolvers`, zod, openapi-typescript, openapi-fetch, Vitest, Testing Library, jsdom, MSW y Playwright, e inicializar shadcn/ui sobre Base UI. Verificar que `pnpm build` sigue compilando.
- [x] 5.3 Configurar Prettier, ESLint (con `sonarjs` y `eslint-config-prettier`) y Vitest con jsdom, y agregar las recetas `frontend-*` y `dev-frontend`. Verificar con `just frontend-lint`.
- [x] 5.4 TDD: escribir el test de la página inicial (muestra "Préstamos en cadena") y verificar que falla.
- [x] 5.5 Implementar la página inicial y el provider de TanStack Query en el layout, y verificar que pasa el test de 5.4.

## 6. Hooks de commit con GGA

- [x] 6.1 Escribir `AGENTS.md` con las reglas de GGA confirmadas en la revisión de esta propuesta y `.gga` con proveedor Claude. Verificar con `gga config`.
- [ ] 6.2 Escribir `.pre-commit-config.yaml` (GGA, Ruff, ESLint y Prettier, con el mensaje si falta `gga`) y sumar `uvx pre-commit install` a `just install`. Verificar con un commit real que GGA corre y devuelve `STATUS: PASSED`.
- [ ] 6.3 Verificar que un archivo con una violación evidente (por ejemplo, `datetime.now()` en `domain/`) hace que GGA rechace el commit, y descartar ese cambio.

## 7. CI y protección de main

- [ ] 7.1 Crear `.github/workflows/ci.yml` con los jobs de backend (con servicio Postgres) y frontend, que corren `just backend-check` y `just frontend-check`. Verificar con el PR de este cambio, que tiene que terminar en verde.
- [ ] 7.2 Configurar con `gh api` la protección de `main` (PR obligatorio, los dos checks obligatorios, conversaciones resueltas, sin force push) y deshabilitar el squash merge. Verificar que un `git push` directo a `main` es rechazado.

## 8. Documentación e integración

- [ ] 8.1 Escribir el `README.md` en español (qué es, cómo se trabajó con OpenSpec, TDD y GGA, requisitos y cómo levantar todo) y `CLAUDE.md` con el brief importado, los comandos reales y la forma de trabajo. Verificar siguiendo el README desde un clon limpio: `just install`, `just db-up`, `just check`.
- [ ] 8.2 Correr `openspec validate base-del-repo --strict` y `just check`, y confirmar que pasan.

## Workflow follow-up

- Mover el issue #1 a "En curso" al empezar a aplicar.
- Archivar el cambio con `/openspec-archive-change` en esta misma rama.
- Pushear `cambio/base-del-repo` y abrir el PR hacia `main` con el resumen, el link a la propuesta y `Closes #1`.
- Mergear sin squash cuando la CI esté en verde y GGA no tenga observaciones, y mover el issue a "Hecho".
