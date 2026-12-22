# 0001. Backend async

- **Estado:** aceptada
- **Fecha:** 2026-12-22

## Contexto

FastAPI admite endpoints sincrónicos (`def`) y asincrónicos (`async def`). Si un endpoint es sincrónico, FastAPI lo ejecuta en un threadpool. Si es asincrónico, lo ejecuta en el event loop, y entonces todo lo que haga entrada y salida (base de datos, red) tiene que ser asincrónico también, o bloquea a los demás requests.

La app hace casi solo entrada y salida contra PostgreSQL, y el brief pide proteger la concurrencia sobre un mismo objeto con transacciones y bloqueos en la base (RN-19a, RN-24a). Además, el proyecto busca mostrar el uso moderno del stack.

## Decisión

El backend es async de punta a punta:

- Endpoints y dependencias de FastAPI con `async def`.
- SQLAlchemy 2.0 en modo async (`AsyncEngine`, `AsyncSession`) con el driver **asyncpg**.
- Alembic con la plantilla async.
- Tests con pytest-asyncio y `httpx.AsyncClient`.
- Todo trabajo de CPU pesado o bloqueante (por ejemplo, el hash de contraseñas con argon2) se ejecuta en un threadpool (`anyio.to_thread.run_sync` o `starlette.concurrency.run_in_threadpool`), nunca directo en el event loop.

## Alternativas consideradas

- **Sincrónico (`def` + SQLAlchemy sync con psycopg).** Más simple y con menos trampas, porque FastAPI lo corre en threads. Se descarta porque la concurrencia queda limitada por el tamaño del threadpool, y porque el objetivo del portfolio es mostrar el modelo async que usa FastAPI.
- **Mezcla de los dos.** Se descarta porque tener dos estilos complica razonar sobre qué bloquea y qué no.

## Consecuencias

- Una llamada bloqueante dentro de `async def` (`time.sleep`, I/O sincrónico, argon2 directo) frena todo el servidor. Lo revisan la regla `ASYNC` de Ruff y una regla de GGA.
- En SQLAlchemy async no hay lazy loading implícito: acceder a una relación no cargada lanza un error. Las relaciones se cargan de forma explícita (`selectinload`, `joinedload`) o se consultan aparte.
- Una `AsyncSession` no se comparte entre tareas concurrentes: hay una por request, entregada por una dependencia.
