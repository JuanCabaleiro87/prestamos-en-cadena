# Proposal

## Why

El repo solo tiene el brief. Antes de implementar cualquier regla de negocio hace falta la base sobre la que se apoyan los cambios 1 a 7. Esa base incluye el monorepo políglota, las dependencias del stack, una base de datos local con una base separada para tests, lint, formato y tipos, revisión de cada commit con GGA y CI. Además, el objetivo del portfolio es que el flujo de trabajo quede visible en el historial, y eso requiere que las herramientas que lo hacen cumplir estén configuradas desde el primer commit de código.

## What Changes

- **Monorepo políglota** sin gestor de workspaces común: `backend/` se maneja con **uv** y `frontend/` con **pnpm**. Un `justfile` en la raíz expone los comandos que corren en los dos paquetes (`just test`, `just lint`, `just typecheck`, `just fmt`, `just check`).
- `backend/`: proyecto de Python 3.15 con uv, con **todas las dependencias del stack instaladas** (FastAPI, Uvicorn, SQLAlchemy 2.0 async con asyncpg, Alembic, Pydantic v2, pydantic-settings, PyJWT, argon2-cffi, slowapi y structlog; para desarrollo, pytest, pytest-asyncio, httpx, Faker, factory_boy, Ruff y pyright). Las carpetas de la arquitectura hexagonal (dominio, aplicación, puertos y adaptadores) quedan creadas. Expone `GET /api/health`, que verifica la conexión con la base, y la documentación OpenAPI, con headers de seguridad, rate limiting y logging estructurado aplicados.
- **Alembic** configurado en modo async contra `DATABASE_URL`, sin modelos ni migraciones todavía.
- `frontend/`: esqueleto de Next.js (App Router) con TypeScript, React Compiler, Tailwind y shadcn/ui, con **todas las dependencias del stack instaladas** (TanStack Query, React Hook Form, zod, openapi-typescript, openapi-fetch, Vitest, Testing Library, MSW y Playwright). Incluye una página inicial con su test.
- **Docker Compose** con PostgreSQL, una base para desarrollo y otra para tests, y `.env.example` en la raíz y en cada paquete.
- **Calidad:** Ruff (lint y formato) y pyright en el backend; ESLint y Prettier en el frontend.
- **Hooks de commit** con el framework `pre-commit`: GGA (proveedor Claude) con reglas propias en `AGENTS.md`, más Ruff, ESLint y Prettier sobre los archivos staged.
- **CI** en GitHub Actions: un job por paquete, con instalación congelada, formato, lint, tipos y tests; el del backend levanta PostgreSQL para el test del health check.
- **ADRs** en `docs/adr/`: 0001 backend async, 0002 `just` como orquestador y 0003 pyright como chequeador de tipos.
- **Protección de `main`** y merges sin squash.
- README en español (qué es el proyecto, cómo se usó el flujo, cómo levantar todo) y `CLAUDE.md` con los comandos reales.

Fuera de este cambio: modelos, migraciones y seed (cambio 1 en adelante), reloj inyectable (llega con el primer uso, en el cambio 1), generación del cliente de la API (se instala ahora y se arma con los primeros endpoints reales), tests e2e con Playwright (se instala ahora y los flujos se escriben con las funcionalidades) y deploy (fase 2).

## Capabilities

### New Capabilities

- `entorno-de-desarrollo`: lo que un desarrollador o la CI pueden esperar del repo: levantar el entorno con pocos comandos, verificar la calidad desde la raíz, que cada commit pase por la revisión de GGA y que la CI valide cada push.
- `salud-del-servicio`: el endpoint de health check del backend y las protecciones transversales de la API (headers de seguridad y rate limiting).

### Modified Capabilities

Ninguna (no hay specs previas).

## Impact

- Archivos nuevos en la raíz: `justfile`, `docker-compose.yml`, `docker/`, `.env.example`, `.pre-commit-config.yaml`, `.gga`, `AGENTS.md`, `CLAUDE.md`, `README.md`, `.github/workflows/ci.yml` y `docs/adr/`.
- Paquetes nuevos: `backend/` y `frontend/`.
- Requisitos locales: uv, just, Node 26, pnpm, Docker, GGA y el CLI de Claude (este último solo para commitear).
