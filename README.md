# Préstamos en cadena

Prestá tus cosas dentro de tus grupos y dejá de preguntarte quién tiene tu taladro.

Una app para prestar libros, juegos y herramientas dentro de **grupos de préstamo**. Los objetos pasan de mano en mano sin volver al dueño, y el dueño siempre sabe dónde está cada uno, quién lo tiene y hace cuánto, gracias a la **cadena de custodia**.

> **Estado:** en construcción. La base del repo (cambio 0) y la autenticación (cambio 1) están listas. El avance de cada parte del MVP se sigue en el [tablero del proyecto](../../issues?q=label%3Acambio) y las reglas de negocio están en el [brief](brief.md).

## Cómo se construye

El repo es también una muestra de un flujo de trabajo con [Claude Code](https://claude.com/claude-code) en un stack nuevo para el autor (Python + FastAPI). El proceso queda a la vista en el historial:

1. **Especificación primero, con [OpenSpec](https://github.com/Fission-AI/OpenSpec).** Cada funcionalidad empieza como un cambio con su propuesta, sus specs (requisitos con escenarios), su diseño y sus tareas, en [`openspec/changes/`](openspec/changes/). Al terminar, el cambio se archiva y sus specs pasan a [`openspec/specs/`](openspec/specs/).
2. **TDD.** Cada tarea se hace en commits chicos: primero el test en rojo, después el código mínimo que lo pone en verde y, cuando hace falta, un refactor.
3. **Revisión de cada commit con IA, con [GGA](https://github.com/Gentleman-Programming/gentleman-guardian-angel).** Un hook de pre-commit le pide a Claude que revise los archivos staged según las reglas de [`AGENTS.md`](AGENTS.md). Si encuentra una violación, el commit no se crea.
4. **Decisiones documentadas.** Las decisiones de arquitectura importantes tienen su ADR en [`docs/adr/`](docs/adr/).
5. **Una rama y un PR por cambio**, con la CI en verde y sin squash, para conservar el ciclo de TDD.

## Arquitectura del backend

Arquitectura hexagonal, con las reglas de negocio aisladas de los frameworks:

```
backend/src/prestamos/
  domain/        entidades y reglas de negocio puras (solo la biblioteca estándar)
  application/   casos de uso que orquestan el dominio
  ports/         interfaces (Protocol) de repositorios y servicios externos
  adapters/
    http/        FastAPI: routers, dependencias y middlewares
    persistence/ SQLAlchemy: engine, sesiones, modelos y repositorios
```

Un test de arquitectura ([`tests/architecture/`](backend/tests/architecture/)) falla si una capa importa lo que no debe, por ejemplo si el dominio importa SQLAlchemy.

## Stack

| Parte          | Tecnologías                                                                                                                                                       |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Backend        | Python 3.15 con uv, FastAPI (async), SQLAlchemy 2 con asyncpg, Alembic, Pydantic v2, PyJWT, argon2, limits y structlog. Tests con pytest, pytest-asyncio y httpx. |
| Frontend       | Next.js 16 (App Router, React Compiler), Tailwind con shadcn/ui sobre Base UI, TanStack Query, React Hook Form con zod. Tests con Vitest, Testing Library y MSW.   |
| Infraestructura | PostgreSQL 19 con Docker Compose, `just` para los comandos y GitHub Actions para la CI.                                                                          |
| Calidad        | Ruff y pyright (modo strict) en el backend; ESLint con sonarjs y Prettier en el frontend; pre-commit con GGA.                                                     |

## Levantarlo en local

Requisitos: [uv](https://docs.astral.sh/uv/), [just](https://just.systems), Node 26, pnpm y Docker. Para commitear, además, [GGA](https://github.com/Gentleman-Programming/gentleman-guardian-angel#installation) y el CLI de Claude.

```bash
cp .env.example .env
cp backend/.env.example backend/.env   # completar JWT_SECRET (32 caracteres o más)
cp frontend/.env.example frontend/.env # el mismo JWT_SECRET que el backend
just install   # dependencias de los dos paquetes (y Python 3.15 si falta) + hooks de commit
just db-up     # PostgreSQL en el puerto 5433, con una base de desarrollo y otra de tests
just check     # formato, lint, tipos y tests de los dos paquetes
```

Después, cada parte en su terminal:

```bash
just dev-backend    # API en http://localhost:8000/api (docs en /api/docs)
just dev-frontend   # Web en http://localhost:3000
```

## Comandos

`just --list` muestra todos. Los principales:

| Comando          | Qué hace                                                    |
| ---------------- | ----------------------------------------------------------- |
| `just check`     | Formato, lint, tipos y tests de los dos paquetes (como la CI) |
| `just test`      | Tests del backend y del frontend                            |
| `just lint`      | Ruff en el backend y ESLint en el frontend                  |
| `just typecheck` | pyright en el backend y tsc en el frontend                  |
| `just fmt`       | Formatea los dos paquetes                                   |
| `just db-up`     | Levanta PostgreSQL con Docker Compose                       |
| `just api-generate` | Regenera el OpenAPI y el cliente tipado del frontend     |

Cada comando tiene su variante por paquete, por ejemplo `just backend-test` o `just frontend-lint`. Los tests aceptan argumentos: `just backend-test -k health`.
