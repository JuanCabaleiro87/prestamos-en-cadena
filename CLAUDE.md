# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Brief del proyecto

El brief es la fuente de verdad del proyecto (reglas de negocio RN-01 a RN-30, supuestos S-xx, alcance, stack y orden de los cambios). Se importa acá para tenerlo presente en cada sesión:

@brief.md

Si algo del código o de un pedido contradice el brief, avisar antes de seguir. Lo marcado como **[SUPUESTO]** se confirma con el usuario antes de especificarlo o implementarlo; cuando se decida, actualizar el brief.

## Comandos

Todo se corre desde la raíz con `just` (`just --list` muestra las recetas). Cada receta general corre en los dos paquetes; las variantes `backend-*` y `frontend-*` corren en uno.

- `just install` (uv sync + pnpm install + hooks de pre-commit) · `just db-up` (PostgreSQL 19 en el puerto **5433**, bases `prestamos` y `prestamos_test`). Requiere `.env`, `backend/.env` y `frontend/.env` copiados de sus `.env.example` (con el mismo `JWT_SECRET` en los dos paquetes).
- `just check` (lo mismo que la CI) · `just test` · `just lint` · `just typecheck` · `just fmt` / `just fmt-check`
- `just dev-backend` (API en el puerto 8000, Swagger en `/api/docs`) · `just dev-frontend` (web en el 3000; reenvía `/api/*` al backend).
- `just api-generate`: exporta el OpenAPI a `backend/openapi.json` y regenera `frontend/src/api/schema.d.ts`. Correrlo después de tocar un endpoint o un modelo de la API y commitear los dos archivos: la CI falla si no están al día.

Un test puntual:

- Backend: `just backend-test tests/integration/test_health.py` o `just backend-test -k health` (cualquier argumento de pytest).
- Frontend: `just frontend-test src/app/page.test.tsx` o `just frontend-test -t "texto del it"`.

Alembic (desde `backend/`): `uv run alembic revision --autogenerate -m "..."`, `uv run alembic upgrade head`. La URL sale de `DATABASE_URL` (ver `migrations/env.py`), nunca de `alembic.ini`. El mensaje de `-m` va en inglés porque da nombre al archivo, y GGA revisa también las migraciones.

## Notas técnicas

- **Recetas de `just`:** en Windows corren en PowerShell y en Linux en `sh`, así que cada línea es un comando simple (sin `&&`, `cd` ni `$VAR`) y la carpeta se elige con `[working-directory]`.
- **Python 3.15:** el formateador escribe `except A, B:` sin paréntesis (PEP 758), y `@asynccontextmanager` se anota con `-> AsyncGenerator[T]`, no con `AsyncIterator` (pyright lo marca como deprecado).
- **pyright strict:** un `# pyright: ignore[regla]` solo con la justificación en el mismo comentario o en el de arriba (lo exige GGA). Casos actuales: `Settings()` en `config.py`, y `jwt.encode`/`jwt.decode` en `adapters/security/tokens.py`.
- **`create_app(settings)`** en `backend/src/prestamos/main.py` concentra toda la configuración global (prefijo `/api`, lifespan con el engine, middlewares, rate limiting). Uvicorn la usa con `--factory` y los tests la llaman con settings propios. Cada `add_middleware` envuelve a los anteriores: el último agregado es el más externo.
- **Middlewares ASGI puros** (no `BaseHTTPMiddleware`): `SecurityHeadersMiddleware` (CSP estricta en la API y otra para `/api/docs`, que carga Swagger UI desde jsdelivr) y `RequestLoggingMiddleware` (evento `request` con método, ruta, código y duración; nunca headers ni cuerpos).
- **Rate limiting:** dependencias propias sobre `limits` (`adapters/http/rate_limit.py`), no slowapi: desde FastAPI 0.168 los routers incluidos quedan anidados y su middleware no los encuentra. El limitador se crea por app en el lifespan, así los tests no comparten contadores. El límite general es una dependencia del router que agrupa la API salvo el health check; login y registro suman el suyo con `rate_limit(name, ...)`.
- **Composición (ADR 0004):** los adaptadores concretos se eligen solo en `adapters/http/dependencies.py`, con alias `Annotated` (`DbSession`, `AppClock`, `Users`, `Auth`, `CurrentUser`...). Los casos de uso de `application/` son funciones `async` que reciben los puertos por nombre. Hay una transacción por request (`get_session`, con commit antes de responder). Si un caso de uso necesita más de cinco puertos (límite de PLR0913), se agrupan en un dataclass, como `MembershipPorts` (alias `Memberships`) o `ItemPorts` (alias `ItemsPorts`); los datos de entrada, también (`NewItem`, `ItemChanges`, con `None` para "no cambia").
- **Rutas protegidas por defecto:** `build_api_router()` en `main.py` arma un router público y uno protegido (`Depends(current_user)`). Una ruta pública nueva va en un router público y además en `PUBLIC_ROUTES` de `tests/integration/test_protected_routes.py`, que falla si alguna ruta queda abierta sin estar en la lista. Un endpoint que necesita al usuario recibe `user: CurrentUser`.
- **Autorización por recurso (ADR 0005):** un endpoint de grupo recibe `group: MemberGroup` o `group: AdminGroup`, que leen `group_id` de la ruta. A quien no es miembro se le responde 404 (igual que si el grupo no existiera); al miembro común que intenta administrar, 403. Los objetos siguen la misma regla con `item: VisibleItem` (dueño o miembro del grupo del objeto) y `item: OwnedItem` (solo el dueño: 403 para quien lo ve, incluido el administrador). La concurrencia la resuelve Postgres: índice único parcial para la invitación pendiente y `SELECT ... FOR UPDATE` al responderla.
- **Objetos:** el estado (`ItemState`, los tres valores de RN-14) existe desde el cambio 3, aunque todo objeto nace disponible; `ensure_with_owner` aplica RN-11. Las categorías son una tabla que carga su migración (el listado vive ahí, no en el código). Al salir de un grupo o ser quitado, los objetos del miembro en ese grupo quedan sin grupo.
- **RN-08 provisoria:** el puerto `ItemsInPlay` lo implementa por ahora `NoItemsYet` (`adapters/persistence/items_in_play.py`), que siempre responde que no hay objetos en juego. El cambio 4 lo reemplaza por la consulta real.
- **Errores de dominio:** cada error hereda de `DomainError` (nombre terminado en `Error`, regla N818 de Ruff) y su código HTTP se agrega a `STATUS_BY_ERROR` en `adapters/http/errors.py`. Los 422 no devuelven el `input` (nunca se repite una contraseña).
- **Logging:** structlog, configurado en `prestamos/observability.py` (`LOG_FORMAT=console|json`). En los tests, `structlog.testing.capture_logs()` captura los eventos; por eso `cache_logger_on_first_use=False`.
- **Tests del backend:** pytest con pytest-asyncio en modo `auto` (los `async def test_...` corren solos) y un solo event loop por sesión. Las fixtures `app` y `client` de `tests/conftest.py` crean una app nueva por test contra `DATABASE_URL_TEST` (el conftest falla si falta o si es igual a `DATABASE_URL`). `ASGITransport` no ejecuta el lifespan, así que `tests/http_client.py::running_client` lo corre a mano. Las dependencias se reemplazan con `app.dependency_overrides`; el reloj, con `app.dependency_overrides[get_clock] = lambda: FixedClock(...)` (`tests/fakes.py`). Los tests de `tests/integration/` aplican las migraciones una vez por sesión y vacían las tablas después de cada test, salvo las de seed (`SEED_TABLES`, hoy `categories`): si una corrida vieja las vació, `alembic downgrade -1` y `upgrade head` contra la base de tests las vuelve a cargar; usan un hasher argon2 rápido (`FAST_HASHER`) y los helpers `register`/`login` de `auth_helpers.py`; para varias personas, la fixture `sign_up` (un cliente con su propia cookie por persona) y los helpers de `tests/integration/people.py` (`create_group`, `invite`, `join`, `create_item`, y `set_state` para tener un objeto que no está con su dueño). Los tests de `application/` usan los fakes en memoria de `tests/fakes.py`, sin base. Todo warning es un error, salvo los listados (justificados) en `filterwarnings` de `pyproject.toml`.
- **Arquitectura:** `tests/architecture/test_layers.py` verifica con `ast` que `domain` solo importe la stdlib y a sí mismo, y que `application` y `ports` no importen `adapters`.
- **Hooks:** `pre-commit` (instalado como herramienta de uv) corre GGA, Ruff, ESLint y Prettier. Si un hook corrige archivos, el commit falla: revisar, `git add` y repetir. Si GGA rechaza un commit, corregir lo que marca; `SKIP=gga` solo con autorización explícita del usuario. Los scripts de `scripts/hooks/` usan `#!/usr/bin/env sh` (con `/bin/sh` pre-commit no los encuentra en Windows).
- **Frontend:** igual que en Puntajes con criterio. La sesión se decide en `src/proxy.ts` (verifica el JWT con `jose` y el mismo `JWT_SECRET` que el backend; la lógica está en `lib/auth/redirect.ts`). Para mockear `next/navigation`, el doble del router se arma dentro de `vi.hoisted`, sin importar helpers (Vitest los sube antes de los imports). Los tests que usan `jose` llevan `// @vitest-environment node`. MSW 3 usa `onUnhandledFrame` (no `onUnhandledRequest`). Las confirmaciones usan `components/confirm-dialog.tsx` (AlertDialog de shadcn). En las páginas dinámicas, `params` es una promesa: con Cache Components se lee dentro de un `<Suspense>` (ver `app/grupos/[id]/page.tsx`), o `next build` falla. Las imágenes de los objetos usan `<img>` común (`components/items/item-image.tsx`), no `next/image`, porque las URLs son de cualquier dominio. El checkbox de Base UI es controlado: con React Hook Form va con `Controller`. `frontend/AGENTS.md` lo escribe `next dev`: leer las guías de `node_modules/next/dist/docs/` antes de usar APIs de Next.

## Forma de trabajo

- **OpenSpec:** un cambio por vez, en el orden de la sección 5 del brief. No empezar a codear un cambio sin su especificación, y antes de cada spec repasar con el usuario las reglas involucradas y los supuestos pendientes.
- **Ramas:** nunca commitear ni pushear a `main`. Cada cambio va en `cambio/<nombre-del-cambio>`, creada desde `main` antes de la propuesta, y termina en un PR a `main` (merge sin squash) que cierra su issue con `Closes #N`.
- **Tablero:** cada cambio tiene su issue en el GitHub Project "Préstamos en cadena"; se mueve a "En curso" al empezar y a "Hecho" al mergear.
- **TDD visible en el historial:** test que falla → código mínimo → refactor, en commits chicos que reflejen ese ciclo.
- **ADRs** en `docs/adr/` para cada decisión de arquitectura importante.
- **Identificadores en inglés**; textos de la interfaz, comentarios, docstrings y commits en español.
