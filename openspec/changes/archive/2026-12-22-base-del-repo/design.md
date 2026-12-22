# Design

## Context

El repo solo tiene `brief.md`, OpenSpec y las skills de Claude Code. El stack ya está elegido en el brief (sección 4), y este diseño solo resuelve cómo se arma la base y las elecciones que el brief dejó abiertas. Entorno de trabajo: Windows con Git Bash, Python 3.15.3, uv 0.14, just 1.60, Node 26 y pnpm 12; la CI corre en Linux. Es el primer proyecto en Python del autor, así que se prefieren las herramientas oficiales o más difundidas del ecosistema, y que cada pieza se pueda explicar.

## Goals / Non-Goals

**Goals:**

- Que los cambios 1 a 7 solo tengan que agregar código de negocio, sin tocar el tooling.
- Que el mismo comando dé el mismo resultado local y en CI (la CI llama a las mismas recetas de `just`).
- Dejar instaladas todas las dependencias del stack, en sus versiones vigentes.
- Dejar la arquitectura hexagonal armada y verificada desde el primer commit.

**Non-Goals:**

- Modelos, migraciones y seed (cambio 1 en adelante).
- Reloj inyectable: se crea con su primer uso real (vencimiento del JWT, cambio 1).
- Generación del cliente de la API desde el OpenAPI y rewrite de `/api` en Next: se instalan las dependencias, y se arman con los primeros endpoints reales (cambio 1).
- Tests e2e con Playwright: se instala ahora y los flujos se escriben con las funcionalidades.
- Correr GGA en la CI: requiere una API key de Anthropic como secreto. Se evalúa cuando el repo sea público.
- Deploy (fase 2).

## Decisions

**Monorepo sin workspace común.** Cada paquete tiene su gestor y su lockfile: `backend/pyproject.toml` + `uv.lock`, y `frontend/package.json` + `pnpm-lock.yaml`. No hay `package.json` en la raíz. El `justfile` de la raíz agrupa las recetas (`install`, `fmt`, `fmt-check`, `lint`, `typecheck`, `test`, `check`, `dev-backend`, `dev-frontend`, `db-up`), cada una con su variante por paquete (`backend-test`, `frontend-lint`, ...). Se descarta un `package.json` en la raíz solo para tooling: mezclaría el backend con pnpm sin necesidad. La elección de `just` sobre `make` queda en el ADR 0002. En Windows, `just` ejecuta las recetas con PowerShell y en Linux con `sh`: por eso cada receta es un comando simple (sin `&&` ni `cd`) y la carpeta se elige con el atributo `[working-directory]`. (Decidido al aplicar: el plan era usar el `sh` de Git Bash, pero no está en el PATH de una terminal PowerShell común.)

**Python y uv.** `backend/.python-version` fija 3.15, que uv descarga si no está instalada. `uv sync --locked` instala exactamente lo del lockfile y falla si `pyproject.toml` no coincide (el equivalente a `pnpm install --frozen-lockfile`). Las dependencias de desarrollo van en el grupo `dev` de `pyproject.toml` (PEP 735), que `uv sync` instala por defecto.

**Estructura del backend (layout `src/`).** El paquete se llama `prestamos`:

```
backend/
  src/prestamos/
    domain/          # entidades y reglas puras: solo stdlib
    application/     # casos de uso; orquestan el dominio
    ports/           # interfaces (Protocol) de repositorios y servicios externos
    adapters/
      http/          # FastAPI: routers, dependencias, middlewares
      persistence/   # SQLAlchemy: engine, sesiones, modelos, repositorios
    config.py        # Settings (pydantic-settings)
    main.py          # create_app(): arma la app; la usan Uvicorn y los tests
  migrations/        # Alembic
  tests/
    unit/            # dominio y aplicación, sin base
    integration/     # adaptadores contra la base de tests
    architecture/    # reglas de dependencias entre capas
```

El layout `src/` evita que los tests importen el código por accidente desde la carpeta en lugar del paquete instalado. Los puertos se definen con `typing.Protocol` (tipado estructural, parecido a una `interface` de TypeScript): un adaptador cumple el puerto si tiene los métodos, sin heredar de él.

**Reglas de capas verificadas con un test.** `tests/architecture/` recorre los imports de cada módulo con `ast` (stdlib) y falla si `domain` importa algo fuera de la stdlib o de `prestamos.domain`, si `application` importa `adapters`, o si `ports` importa `adapters`. Se descarta `import-linter` para no sumar una dependencia que el brief no lista, ya que esta regla cabe en un test de pocas líneas. GGA también la revisa, pero el test es determinista.

**`create_app()` como factory.** `main.py` expone `create_app(settings)`, que registra routers, middlewares, el limitador y el manejo de errores. Uvicorn la usa con `--factory`, y los tests la llaman con settings propios. Así toda configuración global vive en un solo lugar (el equivalente de `configureApp` en el proyecto anterior). Todas las rutas van bajo el prefijo `/api`. OpenAPI se publica en `/api/openapi.json` y Swagger UI en `/api/docs`.

**Configuración con pydantic-settings.** `Settings` lee las variables de entorno y `backend/.env`, y las valida al arrancar: si falta `DATABASE_URL` la app no arranca. Variables de este cambio: `DATABASE_URL`, `DATABASE_URL_TEST`, `RATE_LIMIT_DEFAULT` (por defecto `100/minute`), `LOG_FORMAT` (`json` o `console`) y `LOG_LEVEL`.

**Base de datos.** SQLAlchemy 2.0 en modo async con asyncpg: un `AsyncEngine` creado en el arranque (lifespan de FastAPI) y cerrado al apagar, y una dependencia `get_session` que entrega una `AsyncSession` por request. Alembic se inicializa con la plantilla `async` (`alembic init -t async migrations`) y lee la URL desde `Settings`, no desde `alembic.ini`, para que no haya credenciales versionadas.

**Health check.** `GET /api/health` ejecuta `SELECT 1` con un timeout corto y responde 200 o 503 según la spec. La verificación de la base es una dependencia de FastAPI, así que el test del 503 la reemplaza con `app.dependency_overrides` por una que falla, sin apagar Postgres. Verificar la base desde el primer cambio obliga a que la CI tenga Postgres desde el día uno, y deja probado el camino async de punta a punta.

**Headers de seguridad.** Middleware ASGI propio de pocas líneas, sin dependencia (en Python no hay un equivalente directo de helmet que sea estándar). CSP `default-src 'none'; frame-ancestors 'none'` para toda la API, salvo `/api/docs`, que carga los scripts de Swagger UI desde su CDN y lleva una CSP que solo permite ese origen. Se implementa como ASGI puro, no con `BaseHTTPMiddleware`, que tiene problemas conocidos con streaming y con el contexto de las tareas async.

**Rate limiting con slowapi.** Límite global por IP (`RATE_LIMIT_DEFAULT`) con almacenamiento en memoria, suficiente para una instancia. El health check queda exento, para que un monitor externo no consuma el cupo. El test del 429 crea la app con un límite bajo (por ejemplo `2/minute`). Los límites específicos de login y registro llegan en el cambio 1.

**Logging estructurado con structlog.** Salida JSON en CI y producción, y salida legible en consola para desarrollo (`LOG_FORMAT`). Un middleware ASGI registra método, ruta, código y duración de cada request. Se elige structlog sobre configurar `logging` a mano porque da eventos con clave-valor sin escribir formatters, y se integra con el `logging` de la stdlib que usan Uvicorn y SQLAlchemy.

**Tests del backend.** pytest con pytest-asyncio en modo `auto` (los tests `async def` corren sin decorador). El cliente HTTP es `httpx.AsyncClient` con `ASGITransport`, que llama a la app en memoria sin levantar un servidor (el equivalente de supertest). Un `conftest.py` crea la app con `DATABASE_URL_TEST`, nunca con la base de desarrollo, y falla si `DATABASE_URL_TEST` no está definida. Faker y factory_boy se instalan sin uso hasta que haya modelos.

**Ruff.** Hace de linter y de formateador (reemplaza a flake8, isort y black, como ESLint + Prettier en uno). Reglas: `E`, `W`, `F`, `I` (orden de imports), `N` (nombres), `UP` (sintaxis moderna), `B` (bugbear), `SIM`, `ASYNC` (llamadas bloqueantes en código async), `S` (bandit, seguridad), `DTZ` (fechas sin zona horaria), `T20` (`print`), `ERA` (código comentado), `C90` con complejidad máxima 10 (en lugar de `sonarjs`), `PL` y `RUF`. En los tests se permite `S101` (`assert`). Largo de línea 100.

**pyright en modo `strict`.** Exige anotar los tipos de funciones públicas y prohíbe los `Any` implícitos. Si una librería sin tipos lo obliga, se relaja solo esa regla en ese archivo. La elección sobre mypy queda en el ADR 0003.

**Frontend.** Igual que en Puntajes con criterio: `create-next-app` con TypeScript, App Router, Tailwind, ESLint, `src/` y React Compiler. Se inicializa shadcn/ui sobre Base UI (`components.json`, `cn`) sin componentes, TanStack Query queda montado en un provider en el layout, y Vitest se configura con jsdom y Testing Library. MSW y Playwright se instalan sin uso. ESLint usa la config de Next más `eslint-plugin-sonarjs` y `eslint-config-prettier`, y Prettier tiene su config en `frontend/`. La página inicial muestra el nombre del proyecto con un detalle de humor, con su test escrito antes.

**Docker Compose.** Un servicio `postgres` con la última versión estable de la imagen oficial (`postgres:<versión>-alpine`, verificada al instalar), un volumen nombrado y un script en `docker/postgres/init/` que crea la base de tests (`prestamos_test`) además de la de desarrollo (`prestamos`). El puerto del host se toma de `.env` y por defecto es el **5433**, para convivir con el PostgreSQL de Puntajes con criterio, que ocupa el 5432 (decidido al aplicar). Se usa `postgres:19-alpine`, la última estable.

**Hooks de commit con `pre-commit`.** Es el gestor de hooks estándar del ecosistema Python y funciona con cualquier lenguaje, así que cubre los dos paquetes sin un `package.json` en la raíz (con husky haría falta uno). Se ejecuta con `uvx pre-commit` (uv lo descarga sin instalarlo en el proyecto), y `just install` deja el hook instalado. `.pre-commit-config.yaml` define, en orden:

1. `gga`: hook local que corre `gga run` sobre lo staged. Si `gga` no está en el PATH, falla con un mensaje que explica cómo instalarlo o cómo omitirlo con `SKIP=gga git commit ...` (la variable estándar de `pre-commit`, que deja a la vista que se omitió).
2. `ruff check --fix` y `ruff format` sobre los `.py` de `backend/`, con el Ruff del lockfile del backend (`uv run --project backend`), para que el hook y la CI usen la misma versión.
3. ESLint y Prettier sobre los archivos de `frontend/`, con un script chico que ajusta las rutas al directorio del paquete.

A diferencia de lint-staged, `pre-commit` no vuelve a agregar los archivos que el formateador corrigió: el commit falla, se hace `git add` y se repite. Es el comportamiento estándar de la herramienta y evita commitear algo distinto de lo que se revisó.

**Configuración de GGA.** `.gga` con `PROVIDER="claude"`, `FILE_PATTERNS="*.py,*.ts,*.tsx"`, `EXCLUDE_PATTERNS="*.d.ts,*.config.ts,*.config.mjs,*/migrations/versions/*"` y `RULES_FILE="AGENTS.md"`. Los tests sí se revisan. Borrador de reglas para `AGENTS.md`, a confirmar al revisar esta propuesta:

- REJECT if: un módulo de `domain/` importa FastAPI, Starlette, SQLAlchemy, Pydantic o cualquier adaptador, o un módulo de `application/` importa adaptadores.
- REJECT if: la lógica de negocio usa `datetime.now()`, `date.today()` o `time.time()` directo en vez del reloj inyectado.
- REJECT if: un router de FastAPI contiene lógica de negocio en vez de delegarla a un caso de uso.
- REJECT if: el estado de un objeto (disponible, prestado, en traspaso, reclamado) cambia fuera de la máquina de estados del dominio.
- REJECT if: un endpoint que toca un grupo, un objeto o un traspaso no verifica la relación del usuario con ese recurso (miembro, administrador, dueño o tenedor) con una dependencia de autorización.
- REJECT if: un endpoint expone datos que las reglas reservan a otro usuario (por ejemplo, el historial completo de custodia a alguien que no es el dueño, RN-29a).
- REJECT if: hay llamadas bloqueantes dentro de código async (`time.sleep`, I/O sincrónico, el hash de argon2 fuera del threadpool).
- REJECT if: hay `Any` explícito, `# type: ignore` o `# noqa` sin justificación en el mismo comentario, `print`, `console.log` o código comentado.
- REJECT if: hay contraseñas, tokens, claves o cadenas de conexión con credenciales escritas en el código (van en variables de entorno).
- REQUIRE: un test para toda regla de dominio o caso de uso nuevo o modificado.
- REQUIRE: validación con modelos de Pydantic en todo body o query del backend, y con zod en todo formulario del frontend.
- REQUIRE: los valores de negocio (por ejemplo, 300 caracteres de descripción) se usan como constantes con nombre, nunca como números sueltos.
- REJECT if: hay identificadores del código (variables, funciones, clases, archivos) en español. Los textos que ve el usuario, los comentarios y los mensajes de commit van en español.
- PREFER: funciones puras y chicas, y `dataclass(frozen=True)` para los valores del dominio.

**CI.** `.github/workflows/ci.yml` corre en `push` a `main` y en `pull_request` hacia `main`, en ubuntu, con dos jobs en paralelo:

- **Backend: formato, lint, tipos y tests.** Con `astral-sh/setup-uv`, `extractions/setup-just` y un servicio `postgres` con la misma imagen del Compose. Corre `uv sync --locked` y `just backend-check`.
- **Frontend: formato, lint, tipos y tests.** Con `pnpm/action-setup` y `actions/setup-node` (`node-version-file: frontend/.nvmrc`, con caché de pnpm). Corre `pnpm install --frozen-lockfile` y `just frontend-check`.

**Protección de `main`.** Se configura con `gh api`: PR obligatorio, los dos checks de CI obligatorios, conversaciones resueltas, sin force push y con `enforce_admins`. En el repo se deshabilita el squash merge para conservar los commits de TDD. No se exigen aprobaciones de revisores, porque con un solo desarrollador bloquearía todos los merges. (Al aplicar: GitHub no permite proteger ramas de repos privados en el plan gratuito, así que el repo pasó a ser público antes de lo previsto.)

**ADRs.** En `docs/adr/`, con numeración de cuatro dígitos y formato corto (contexto, decisión, alternativas consideradas, consecuencias), en español:

- `0001-backend-async.md`: FastAPI y SQLAlchemy async con asyncpg; costo: hay que cuidar las llamadas bloqueantes (argon2 en threadpool) y la carga de relaciones (sin lazy loading implícito).
- `0002-orquestador-just.md`: `just` sobre `make`.
- `0003-chequeador-de-tipos-pyright.md`: pyright en modo strict sobre mypy.

## Risks / Trade-offs

- [Python 3.15 salió hace poco y alguna dependencia con extensiones en C (asyncpg, argon2-cffi) podría no tener wheels para 3.15 en Windows] → Se verifica con `uv sync` en la tarea 2.2. Si falta alguna, se fija la última versión de Python que tenga todos los wheels y se anota acá y en el brief.
- [Versiones muy nuevas pueden ser incompatibles entre sí] → Se verifica con `just check` antes de cerrar el cambio. Lo que se tenga que fijar se anota acá. Lo que pasó al aplicar:
  - Todas las dependencias tienen wheels para Python 3.15 en Windows (asyncpg, argon2-cffi-bindings, greenlet, pydantic-core), así que no hizo falta bajar de versión.
  - uv instaló SQLAlchemy 2.1, la versión vigente de la serie 2.x. Mantiene la API de la 2.0 que nombra el brief (estilo `select()`, `Mapped[...]`, async).
- [GGA y `pre-commit` necesitan `gga`, `claude` y `uvx` en el PATH del proceso que commitea, y VS Code puede no tener el PATH actualizado después de instalar uv] → Reiniciar VS Code. El hook da un mensaje claro si no encuentra `gga`.
- [Cada commit consume una llamada a Claude y tarda unos segundos] → La caché de GGA saltea los archivos ya aprobados, y el ciclo de TDD hace commits chicos.
- [La CSP relajada de `/api/docs` depende de un CDN] → Solo afecta a la documentación, no a la API.
- [slowapi tiene poco mantenimiento: la 0.1.10 usa `asyncio.iscoroutinefunction`, que se elimina en Python 3.16] → En 3.15 solo emite un `DeprecationWarning`, silenciado de forma puntual en la config de pytest (donde todo otro warning es un error). Si al pasar a 3.16 no hay una versión corregida, se reemplaza por un middleware propio sobre la librería `limits`, que es la que slowapi usa por dentro.
- [El rate limiting en memoria no se comparte entre instancias] → Alcanza para el MVP, que corre una sola instancia. Si hiciera falta, slowapi admite Redis.
- [Las reglas de GGA son un borrador] → Quedan en `AGENTS.md`, versionadas. Ajustarlas invalida la caché de GGA, lo cual es lo deseado.
