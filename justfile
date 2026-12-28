# Comandos del monorepo. `just --list` muestra todas las recetas.
# Cada receta general corre en los dos paquetes y falla si falla cualquiera.
#
# Las recetas son comandos simples (sin `&&` ni `cd`), y la carpeta se elige
# con [working-directory], para que funcionen igual en PowerShell (Windows)
# y en sh (Linux, CI).

set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

# Lista las recetas
[private]
default:
    @just --list

# Instala las dependencias de los dos paquetes y los hooks de commit
[group('general')]
install: backend-install frontend-install hooks-install

# Instala los hooks de commit (GGA, Ruff, ESLint y Prettier). pre-commit queda como
# herramienta de uv, fuera de la caché, para que el hook no se rompa al limpiarla.
[group('general')]
hooks-install:
    uv tool install pre-commit
    uv tool run pre-commit install

# Formatea el código de los dos paquetes
[group('general')]
fmt: backend-fmt frontend-fmt

# Verifica el formato sin modificar archivos
[group('general')]
fmt-check: backend-fmt-check frontend-fmt-check

# Corre los linters
[group('general')]
lint: backend-lint frontend-lint

# Chequea los tipos
[group('general')]
typecheck: backend-typecheck frontend-typecheck

# Corre los tests
[group('general')]
test: backend-test frontend-test

# Formato, lint, tipos y tests de los dos paquetes (lo mismo que la CI)
[group('general')]
check: backend-check frontend-check

# Regenera el OpenAPI del backend y, a partir de él, los tipos del cliente del frontend
[group('general')]
api-generate: backend-openapi frontend-api-generate

# Levanta PostgreSQL con Docker Compose y espera a que esté listo
[group('general')]
db-up:
    docker compose up -d --wait

# --- Backend -------------------------------------------------------------

# Instala las dependencias del backend (y Python 3.15 si falta)
[group('backend')]
[working-directory: 'backend']
backend-install:
    uv sync

# Formatea el backend con Ruff
[group('backend')]
[working-directory: 'backend']
backend-fmt:
    uv run ruff format .

# Verifica el formato del backend
[group('backend')]
[working-directory: 'backend']
backend-fmt-check:
    uv run ruff format --check .

# Lint del backend con Ruff
[group('backend')]
[working-directory: 'backend']
backend-lint:
    uv run ruff check .

# Chequea los tipos del backend con pyright
[group('backend')]
[working-directory: 'backend']
backend-typecheck:
    uv run pyright

# Corre los tests del backend (acepta argumentos de pytest)
[group('backend')]
[working-directory: 'backend']
backend-test *args:
    uv run pytest {{args}}

# Levanta la API en http://localhost:8000 con recarga automática (docs en /api/docs)
[group('backend')]
[working-directory: 'backend']
dev-backend:
    uv run uvicorn prestamos.main:create_app --factory --reload --port 8000

# Exporta la especificación OpenAPI a backend/openapi.json
[group('backend')]
[working-directory: 'backend']
backend-openapi:
    uv run python -m prestamos.openapi_export

# Formato, lint, tipos y tests del backend
[group('backend')]
backend-check: backend-fmt-check backend-lint backend-typecheck backend-test

# --- Frontend ------------------------------------------------------------

# Instala las dependencias del frontend con el lockfile
[group('frontend')]
[working-directory: 'frontend']
frontend-install:
    pnpm install

# Formatea el frontend con Prettier
[group('frontend')]
[working-directory: 'frontend']
frontend-fmt:
    pnpm format

# Verifica el formato del frontend
[group('frontend')]
[working-directory: 'frontend']
frontend-fmt-check:
    pnpm format:check

# Lint del frontend con ESLint
[group('frontend')]
[working-directory: 'frontend']
frontend-lint:
    pnpm lint

# Chequea los tipos del frontend con tsc
[group('frontend')]
[working-directory: 'frontend']
frontend-typecheck:
    pnpm typecheck

# Corre los tests del frontend (acepta argumentos de Vitest)
[group('frontend')]
[working-directory: 'frontend']
frontend-test *args:
    pnpm test {{args}}

# Build de producción del frontend: detecta errores que next dev no muestra (por ejemplo, de prerenderizado)
[group('frontend')]
[working-directory: 'frontend']
frontend-build:
    pnpm build

# Levanta la web en http://localhost:3000
[group('frontend')]
[working-directory: 'frontend']
dev-frontend:
    pnpm dev

# Genera src/api/schema.d.ts desde backend/openapi.json
[group('frontend')]
[working-directory: 'frontend']
frontend-api-generate:
    pnpm api:generate

# Formato, lint, tipos, tests y build del frontend
[group('frontend')]
frontend-check: frontend-fmt-check frontend-lint frontend-typecheck frontend-test frontend-build
