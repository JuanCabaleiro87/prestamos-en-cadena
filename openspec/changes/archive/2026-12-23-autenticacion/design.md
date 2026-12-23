# Design

## Context

El backend tiene el health check, los middlewares globales y la estructura hexagonal con las capas vacías. Este cambio escribe el primer código de dominio, de casos de uso y de puertos, así que fija cómo se conectan las capas para el resto del proyecto. Decisiones tomadas con el usuario antes de este diseño: reglas de usuario y contraseña como en Puntajes con criterio (con el tope de contraseña en 128, porque argon2 no tiene el límite de 72 bytes de bcrypt), un único JWT de 7 días sin refresh, todas las páginas protegidas salvo `/ingresar` y `/registro`, y 5 intentos por minuto en el login y en el registro.

Versiones instaladas que importan acá: FastAPI 0.168 (rechaza por defecto los cuerpos que no son JSON y admite `Depends(..., scope="function")`), PyJWT 2.15, argon2-cffi 25.1, limits 5.8 y Python 3.15 (con `uuid.uuid7()` en la stdlib).

## Goals / Non-Goals

**Goals:**

- Que los cambios 2 a 7 solo tengan que pedir `CurrentUser` en sus endpoints e incluir sus routers en el router protegido, sin tocar la infraestructura de autenticación.
- Dejar armado el patrón de capas que van a repetir los próximos cambios: dominio puro, casos de uso que reciben puertos, adaptadores conectados con `Depends`, y errores de dominio traducidos a HTTP en un solo lugar.
- Tests de los casos de uso sin base (con fakes de los puertos) y tests de integración contra la base real.

**Non-Goals:**

- Refresh tokens, revocación de sesiones, cambio o recuperación de contraseña y borrado de cuenta.
- Búsqueda de usuarios (llega con las invitaciones, cambio 2).
- Autorización por recurso concreta (miembro, administrador, dueño, tenedor): cada cambio la agrega con sus recursos. Acá queda solo la exigencia de sesión.
- Tokens CSRF (ver Riesgos).
- Tests e2e con Playwright: se escriben cuando haya un flujo de punta a punta que valga la pena (préstamos).

## Decisions

**Dominio (`domain/users.py`).** El dominio solo usa la stdlib:

- `User`: `dataclass(frozen=True)` con `id: UUID`, `username: str`, `password_hash: str` y `created_at: datetime`.
- Las constantes de las reglas, con nombre: `USERNAME_MIN_LENGTH = 3`, `USERNAME_MAX_LENGTH = 20`, `USERNAME_PATTERN`, `PASSWORD_MIN_LENGTH = 8` y `PASSWORD_MAX_LENGTH = 128`.
- `normalize_username(raw) -> str` valida y pasa a minúsculas. `validate_password(raw)` controla el largo.
- Errores de dominio, que heredan de `DomainError`: `InvalidUsernameError`, `InvalidPasswordError`, `UsernameTakenError` e `InvalidCredentialsError`.

El esquema HTTP de Pydantic usa las mismas constantes en sus `Field(...)`, así las reglas se escriben una sola vez. El dominio las vuelve a validar, para que el caso de uso sea correcto aunque lo llame otro adaptador. El id es un UUID v7 (`uuid.uuid7()`, en la stdlib desde 3.14): es ordenable por fecha de creación y por eso indexa mejor que un v4 en una clave primaria.

**Puertos (`ports/`).** Son `Protocol`, como en el resto del proyecto:

- `UserRepository` (`get_by_id`, `get_by_username` y `add`, que lanza `UsernameTakenError` si el nombre ya existe).
- `PasswordHasher` (`hash` y `verify`, los dos `async`).
- `SessionTokens` (`issue(user_id, now) -> str` y `read(token, now) -> UUID | None`).
- `Clock` (`now() -> datetime`, con zona horaria UTC).

**Casos de uso (`application/auth.py`).** Son funciones `async` que reciben los datos y los puertos como parámetros: `register_user`, `authenticate` y `get_current_user`. No saben nada de HTTP ni de SQLAlchemy, y los tests unitarios los llaman con fakes en memoria (`tests/fakes.py`: repositorio, hasher instantáneo y reloj fijo). Se eligen funciones en vez de clases con `__call__` porque son más fáciles de leer y no necesitan estado. Si un caso de uso acumula muchos puertos, se agrupan en un dataclass.

**Contraseñas con argon2 en un threadpool (`adapters/security/passwords.py`).** `Argon2PasswordHasher` envuelve a `argon2.PasswordHasher` (argon2id con los parámetros por defecto de la librería, los del perfil RFC 9106 de bajo consumo de memoria). Calcular un hash lleva decenas de milisegundos de CPU, así que se ejecuta con `anyio.to_thread.run_sync`: el event loop sigue atendiendo otros requests mientras tanto. Es el mismo pool que FastAPI usa para los endpoints sincrónicos, y está limitado a 40 hilos.

`authenticate` responde en un tiempo comparable aunque el usuario no exista: en ese caso verifica igual la contraseña contra un hash de relleno, que se calcula una vez la primera vez que hace falta. Así la duración no revela qué usuarios existen. Los tests de integración reemplazan el hasher por uno de argon2 con parámetros mínimos, mediante `dependency_overrides`, para que cada registro no tarde lo que tarda en producción. El hasher real se prueba en sus tests unitarios.

**Tokens con PyJWT (`adapters/security/tokens.py`).** `JwtSessionTokens` firma con HS256 y `JWT_SECRET`, que es obligatorio y tiene que tener al menos 32 caracteres. El payload lleva `sub` (el id), `iat` y `exp`, calculados con el `now` del reloj. Al leer, se fija el algoritmo (`algorithms=["HS256"]`, para que no se pueda pedir `none`) y se exigen `sub`, `iat` y `exp`. El vencimiento se compara contra el reloj inyectado y no contra la hora del sistema, para poder probarlo sin esperar 7 días: PyJWT decodifica sin verificar `exp` y la comparación se hace después. Cualquier error de firma, formato o vencimiento devuelve `None`, que se trata como "sin sesión".

**Reloj inyectable.** `SystemClock` (`adapters/clock.py`) devuelve `datetime.now(UTC)`. La dependencia `get_clock` lo entrega, y los tests la reemplazan con un reloj fijo. Es el primer uso real del reloj que pide el brief, y el mismo que van a usar la cadena de custodia y el contador de días.

**Persistencia (`adapters/persistence/`).**

- `UserRecord` es el modelo de SQLAlchemy con `Mapped[...]`, sobre la tabla `users`: `id` UUID como clave primaria, `username` `String(20)` único, `password_hash` `Text` y `created_at` `timestamptz`.
- Se separa de `User` a propósito: el dominio no conoce SQLAlchemy, y el repositorio traduce entre los dos.
- `SqlAlchemyUserRepository.add` hace `flush()` dentro de un savepoint (`begin_nested`). Si Postgres rechaza el nombre por el índice único, convierte el `IntegrityError` en `UsernameTakenError`. Así dos registros simultáneos terminan uno en 201 y otro en 409: decide la base, no una consulta previa que podría correr en paralelo.
- La unicidad sin mayúsculas se garantiza normalizando a minúsculas antes de guardar y de buscar. Es más simple que `citext` o un índice por expresión, y el dominio ya normaliza.
- La primera migración se escribe con `alembic revision --autogenerate` y se revisa a mano.

**Una transacción por request.** `get_session` abre la sesión y una transacción (`async with session.begin()`). Si el endpoint termina bien, se hace commit; si lanza una excepción, rollback. La dependencia se declara con `scope="function"`, así el commit ocurre antes de enviar la respuesta, y un commit que falla da 500 en lugar de un 201 que no se guardó. Se descarta un puerto `UnitOfWork` explícito: con una transacción por request alcanza por ahora, y los bloqueos del cambio 4 (`SELECT ... FOR UPDATE`) funcionan dentro de esa misma transacción.

**Composición con `Depends` (ADR 0004).** `adapters/http/dependencies.py` es la raíz de composición: ahí, y solo ahí, se eligen los adaptadores concretos.

- `get_user_repository(session)`, `get_password_hasher()`, `get_session_tokens(settings)` y `get_clock()` devuelven el tipo del puerto, no el del adaptador.
- `Settings` pasa a vivir en `app.state.settings`, para que cada app de test tenga la suya.
- Los routers piden los puertos con alias `Annotated` (`Users = Annotated[UserRepository, Depends(get_user_repository)]`) y se los pasan al caso de uso.
- Se descarta un contenedor de inyección de dependencias (como `dependency-injector`): `Depends` ya resuelve el grafo y se reemplaza en los tests con `dependency_overrides`.

**Sesión obligatoria por defecto.** `create_app` arma dos routers bajo `/api`:

- `public`: salud, registro, login y logout.
- `protected = APIRouter(dependencies=[Depends(current_user)])`: todo lo demás. En este cambio, `GET /auth/me`.

`current_user` (la dependencia; el caso de uso es `get_current_user`) lee la cookie `session` con `APIKeyCookie(name="session", auto_error=False)`. Así Swagger documenta el mecanismo de autenticación y muestra el candado en las rutas protegidas. Después valida el token con el reloj, carga el usuario de la base y responde 401 si algo falla. Los endpoints que necesitan el usuario piden `CurrentUser = Annotated[User, Depends(current_user)]`, y FastAPI reutiliza el resultado dentro del mismo request, sin una segunda consulta.

Un test de integración falla si alguna ruta de la API no exige sesión y no está en la lista explícita de públicas. Lee el OpenAPI de la app: FastAPI marca con `security` cada operación que depende del esquema de la cookie (que solo usa `current_user`), ya sea por su router o por el endpoint. (Decidido al aplicar: el plan era recorrer `app.routes`, pero desde FastAPI 0.168 los routers incluidos quedan anidados como `_IncludedRouter` y recorrerlos exige APIs privadas. Un test de control, con una ruta abierta agregada solo en el test, lo detectó: el primer intento pasaba sin revisar ninguna ruta.) La documentación (`/api/docs`, `/api/openapi.json`) no figura en el OpenAPI, y las rutas con `include_in_schema=False` tampoco: no hay ninguna. Se descartan otras dos opciones:

- Una dependencia global con una marca `@public`: es menos explícita y más difícil de leer.
- Proteger ruta por ruta: es fácil olvidarse una.

**Errores de dominio a HTTP en un solo lugar.** `adapters/http/errors.py` registra un exception handler para `DomainError`, que usa una tabla de tipo de error a código HTTP: `UsernameTakenError` → 409, `InvalidCredentialsError` → 401, `InvalidUsernameError` e `InvalidPasswordError` → 422. El handler responde `{"detail": "<mensaje en español>"}`. Los próximos cambios suman filas a la tabla en lugar de poner `try/except` en cada router. Los errores de validación de Pydantic quedan con el 422 estándar de FastAPI, con un error por campo. El modelo de entrada usa `extra="forbid"`, así un campo de más (como `role`) da 422.

**Endpoints** (`/api/auth`):

| Endpoint         | Respuesta | Notas                                              |
| ---------------- | --------- | -------------------------------------------------- |
| `POST /register` | 201       | Público, con límite propio. Setea la cookie.       |
| `POST /login`    | 200       | Público, con límite propio. Setea la cookie.       |
| `POST /logout`   | 204       | Público. Borra la cookie, haya sesión o no.        |
| `GET /me`        | 200       | Protegido. Usuario actual, leído de la base.       |

Las respuestas usan `UserResponse` (`id` y `username`). El token nunca va en el cuerpo.

**Cookie.** Se llama `session` y va con `HttpOnly`, `SameSite=Lax`, `Path=/` y `Max-Age` de 7 días. Lleva `Secure` salvo que `SESSION_COOKIE_SECURE=false`: el valor por defecto es `true` y el `.env.example` lo pone en `false` para desarrollo. La duración (`SESSION_DURATION = timedelta(days=7)`) es una constante con nombre, compartida por el token y la cookie.

**Límites de requests con `limits`, sin slowapi.** (Decidido al aplicar, con el usuario.) El middleware de slowapi busca el endpoint de cada request recorriendo `app.routes`. Desde FastAPI 0.168, los routers incluidos quedan anidados como `_IncludedRouter`, sin `endpoint`, así que slowapi no encontraba ninguno y el límite general del cambio 0 nunca se aplicó a las rutas de la API. El test de entonces usaba `/api/openapi.json`, una ruta de primer nivel, y no lo detectó. Se reemplaza slowapi por dependencias propias sobre `limits`, la librería que slowapi usa por dentro. Así también desaparece el `DeprecationWarning` que iba a romper en Python 3.16.

- Un `MovingWindowRateLimiter` async con almacenamiento en memoria, creado en el lifespan (la versión async de `limits` necesita el event loop andando) y guardado en `app.state`. Cada app de test tiene el suyo.
- `rate_limit(name, limit_of)` arma una dependencia que cuenta los requests de cada IP bajo `name`, con el límite que saca de la configuración. Al superarlo responde 429 con el mismo mensaje de humor.
- El límite general (`RATE_LIMIT_DEFAULT`) es una dependencia del router que agrupa toda la API salvo el health check, que queda afuera para que un monitor no consuma el cupo. La documentación tampoco tiene límite.
- El login y el registro suman su propio límite (`AUTH_RATE_LIMIT`, por defecto `5/minute`), cada uno con su contador.
- Los tests usan límites bajos en settings propios. Para la ventana que se renueva usan un límite por segundo, y esperan ese segundo.


**Logs sin datos sensibles.** El evento `request` ya excluye cuerpos y headers. Se agrega un evento `auth` (registro, login exitoso y login fallido) con el usuario normalizado pero sin la contraseña. Un test con `capture_logs()` verifica que ningún evento contenga la contraseña usada.

**Cliente de la API generado.**

- `just api-generate` corre dos recetas. `backend-openapi` ejecuta `uv run python -m prestamos.openapi_export`, que construye la app sin levantar el lifespan, sin servidor y sin base, y escribe `backend/openapi.json`. Después `frontend-api-generate` corre `openapi-typescript ../backend/openapi.json -o src/api/schema.d.ts`.
- Los dos archivos se versionan.
- En la CI, cada job verifica lo suyo con `git diff --exit-code`: el del backend regenera `openapi.json` y el del frontend regenera `schema.d.ts` desde el `openapi.json` versionado. Así ninguno de los dos jobs necesita la herramienta del otro.
- El frontend usa `openapi-fetch` con esos tipos, en `src/api/client.ts`.

**Frontend y API en el mismo origen.** `next.config.ts` reescribe `/api/:path*` a `${API_URL}/api/:path*`. El navegador habla siempre con el origen de Next, así la cookie es de primera parte y no hace falta configurar CORS.

El rewrite agrega `X-Forwarded-For`, y Uvicorn lo usa como IP del cliente cuando el pedido viene de `127.0.0.1`. Por eso el límite de intentos sigue siendo por persona y no compartido por todos los que pasan por Next. Esto lo hace Uvicorn y no la app, así que los tests en memoria no lo cubren: se verifica a mano en la prueba del flujo completo, con dos `X-Forwarded-For` distintos a través del puerto de Next.

**`proxy.ts` (el middleware de Next 16).** Verifica el JWT de la cookie con `jose` y el mismo `JWT_SECRET`, solo para decidir redirecciones. La seguridad la sigue garantizando el backend. La decisión vive en una función pura, `resolveRedirect(path, hasSession)`, con tests unitarios, y `proxy.ts` solo la llama. El `matcher` excluye `/api`, `_next` y los archivos estáticos. Se descarta llamar a `/api/auth/me` desde el proxy: sumaría un request al backend en cada navegación.

**Pantallas.**

- `/registro` e `/ingresar`: formularios con React Hook Form y zod. Los esquemas de zod repiten las reglas del backend en `src/lib/auth-rules.ts`, con un comentario que apunta a las constantes del dominio.
- Mutaciones con TanStack Query. Al terminar invalidan la query `me` y redirigen a `?next=` (solo si es una ruta interna, con una función `safeNext` probada) o a `/`.
- Los errores 409, 401 y 429 se muestran en el campo o en el formulario, con textos en español y algo de humor.
- El encabezado del layout usa la query `me` para mostrar el usuario y el botón "Salir".
- La página inicial dice que pronto van a estar ahí los grupos.
- Los tests de componentes usan MSW con los tipos del cliente generado.

**CI.** El job del backend ya tiene Postgres. Suma `JWT_SECRET` (un valor fijo, solo para CI) y el paso que verifica `openapi.json`. Las migraciones las aplica una fixture de sesión de pytest: ejecuta `alembic upgrade head` sobre la base de tests en un hilo aparte, porque el `env.py` async usa su propio `asyncio.run`. Después de cada test de integración, una fixture vacía las tablas con `TRUNCATE`. Un test compara los modelos con la base migrada (`alembic.autogenerate.compare_metadata`) y falla si falta una migración. El job del frontend suma la verificación de `schema.d.ts`.

## Risks / Trade-offs

- [Un JWT de 7 días no se puede revocar antes de vencer] → El backend carga el usuario en cada request, así que una cuenta borrada pierde el acceso al instante. Aceptable para el MVP; los refresh tokens quedan como mejora.
- [CSRF con cookies] → `SameSite=Lax` impide que otro sitio mande la cookie en un POST. Además, FastAPI rechaza los cuerpos que no son JSON, que un formulario de otro sitio no puede enviar sin una consulta previa del navegador (lo verifica un test). No se agregan tokens CSRF.
- [`JWT_SECRET` compartido entre backend y frontend] → Los dos lo leen de su `.env`, y los `.env.example` dicen que tienen que coincidir. Si no coinciden, el proxy trata a todos como sin sesión, pero la seguridad no depende de él.
- [Los límites en memoria se reinician con el backend y no se comparten entre instancias] → Alcanza para una sola instancia.
- [Detrás de un proxy que no sea Next o en otra máquina, la IP sería la del proxy] → Uvicorn solo confía en `X-Forwarded-For` que llega desde `127.0.0.1`. Si se hace un deploy (fase 2), se configura `--forwarded-allow-ips` para ese entorno. En local el cliente también es `127.0.0.1`, así que un `X-Forwarded-For` inventado por el cliente pasa (verificado a mano). Con un deploy no pasa: Next agrega la IP real al final de la lista y Uvicorn toma la última dirección que no es de confianza.
- [`openapi-typescript` declara soporte hasta TypeScript 5 y el repo usa TypeScript 6] → Se usa solo para generar tipos. Si falla, se fija una versión de TypeScript 5 solo para esa herramienta y se anota acá.
- [Hashear con los parámetros reales en cada test haría lenta la suite] → Los tests de integración usan un hasher de argon2 con parámetros mínimos. El hasher real tiene sus propios tests unitarios.
