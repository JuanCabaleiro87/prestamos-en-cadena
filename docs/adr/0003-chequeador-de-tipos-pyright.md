# 0003. Chequeador de tipos: pyright

- **Estado:** aceptada
- **Fecha:** 2026-12-22

## Contexto

Python no verifica las anotaciones de tipos al ejecutar: hace falta una herramienta aparte, que cumple el rol de `tsc --noEmit` en TypeScript. Las opciones principales son mypy y pyright. El código usa Pydantic v2 y SQLAlchemy 2.0, que traen sus propios tipos, y la edición se hace en VS Code, cuya extensión de Python (Pylance) usa el motor de pyright.

## Decisión

Se usa **pyright** en modo `strict`, configurado en `backend/pyproject.toml` y ejecutado con `just backend-typecheck`, local y en CI. Si una librería sin tipos lo exige, la regla se relaja solo en ese archivo y con un comentario que lo justifique.

## Alternativas consideradas

- **mypy.** Es el chequeador histórico y el más difundido, y tiene plugins (por ejemplo, el de Pydantic). Se descarta porque es más lento y porque, al usar un motor distinto del editor, VS Code y la CI pueden marcar errores diferentes. Pydantic v2 y SQLAlchemy 2.0 no necesitan plugins con pyright.

## Consecuencias

- El editor y la CI marcan los mismos errores.
- El modo `strict` exige anotar las funciones y prohíbe los `Any` implícitos, como `strict: true` en TypeScript.
- pyright se instala como dependencia de desarrollo del backend con el paquete de PyPI, que usa el Node instalado (o descarga uno la primera vez que corre).
