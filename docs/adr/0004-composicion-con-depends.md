# 0004. Composición de la arquitectura hexagonal con `Depends`

- **Estado:** aceptada
- **Fecha:** 2026-12-23

## Contexto

El backend sigue una arquitectura hexagonal:

- **Dominio** (`domain/`): entidades y reglas puras, que solo importan la biblioteca estándar.
- **Casos de uso** (`application/`): orquestan el dominio.
- **Puertos** (`ports/`): interfaces de lo que los casos de uso necesitan del exterior (repositorios, hash de contraseñas, tokens, reloj).
- **Adaptadores** (`adapters/`): implementan los puertos con SQLAlchemy, argon2, PyJWT y la hora del sistema, y exponen la API con FastAPI.

Falta decidir dónde y cómo se elige qué adaptador recibe cada caso de uso. Es la "raíz de composición", que en NestJS resuelve el contenedor de módulos y providers. La decisión tiene que permitir probar los casos de uso sin base y reemplazar cualquier adaptador en los tests de integración.

## Decisión

- **Los puertos son `typing.Protocol`.** Un adaptador cumple el puerto si tiene sus métodos, sin heredar de él (tipado estructural, como una `interface` de TypeScript). pyright verifica que lo cumpla donde se usa.
- **Los casos de uso son funciones `async`** que reciben los datos y los puertos como parámetros con nombre, por ejemplo `register_user(username, password, *, users, hasher, clock)`. No conocen FastAPI ni SQLAlchemy.
- **La raíz de composición es `adapters/http/dependencies.py`.** Es el único lugar donde se instancian los adaptadores concretos: una función por puerto (`get_user_repository`, `get_password_hasher`, `get_session_tokens`, `get_clock`), declarada con el tipo del puerto y no con el del adaptador. Los routers piden los puertos con alias `Annotated` (`Users`, `Hasher`, `Tokens`, `AppClock`) y se los pasan al caso de uso.
- **Las dependencias que siempre van juntas se agrupan en un dataclass**, que FastAPI arma con `Depends()` resolviendo cada campo (por ejemplo `AuthPorts`, con el alias `Auth`). Así un endpoint no recibe siete parámetros.
- **Los errores de dominio se traducen a HTTP en un solo lugar** (`adapters/http/errors.py`): una tabla de tipo de error a código de respuesta.
- **En los tests:**
  - Los casos de uso se prueban con fakes en memoria de los puertos (`tests/fakes.py`), sin base ni HTTP.
  - Los tests de integración usan los adaptadores reales contra la base de tests, y reemplazan los que hace falta (el reloj, el hasher) con `app.dependency_overrides`.

## Alternativas consideradas

- **Un contenedor de inyección de dependencias** (`dependency-injector`, `punq`). Agrega una librería y un segundo mecanismo de inyección al lado de `Depends`, que ya resuelve el grafo por request, maneja el ciclo de vida (la sesión de base con `yield`) y se reemplaza en los tests con `dependency_overrides`. Se descarta.
- **Casos de uso como clases con los puertos en el constructor.** Es el estilo habitual en Java o NestJS. En Python, una función con parámetros con nombre dice lo mismo con menos código, y no hace falta guardar estado entre llamadas. Si un caso de uso llegara a necesitar muchos puertos, se agrupan en un dataclass.
- **Clases base abstractas (`abc.ABC`) en lugar de `Protocol`.** Obligan a los adaptadores y a los fakes a heredar del puerto. Con `Protocol`, la dependencia apunta solo hacia el dominio y los puertos.
- **Que los routers instancien los adaptadores.** Mezcla HTTP con la elección de la infraestructura y obliga a parchear módulos (`mock.patch`) para probar.

## Consecuencias

- Las reglas de dependencia se cumplen y se verifican: `tests/architecture/` falla si `domain` importa algo fuera de la stdlib, o si `application` o `ports` importan `adapters`.
- Cambiar una implementación (por ejemplo, el almacenamiento de los tokens) es cambiar una función de `dependencies.py`, sin tocar los casos de uso ni los routers.
- Los tests de los casos de uso son rápidos y no necesitan Docker.
- Hay más archivos y más indirección que en un CRUD con los modelos de SQLAlchemy en los endpoints. Se acepta porque las reglas de préstamos (cambios 4 a 6) son el centro del proyecto y tienen que probarse aisladas.
