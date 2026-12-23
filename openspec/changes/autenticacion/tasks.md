# Tasks

## 1. Configuración y base de tests

- [x] 1.1 TDD: tests de `Settings` (falta `JWT_SECRET`, secreto de menos de 32 caracteres, valores por defecto de `SESSION_COOKIE_SECURE` y `AUTH_RATE_LIMIT`) en rojo, y los campos nuevos en verde. Guardar los settings en `app.state.settings` y agregar las variables a `backend/.env.example` y al job del backend en la CI.
- [x] 1.2 Fixtures de integración: una de sesión que aplica `alembic upgrade head` a la base de tests en un hilo aparte, y una que vacía las tablas después de cada test. Verificar que `just backend-test` sigue en verde.
- [x] 1.3 TDD: test de `get_session` con una ruta de prueba registrada solo en el test (escribe y lanza una excepción → no queda nada; escribe y termina bien → queda guardado) en rojo, y la transacción por request con `scope="function"` en verde.

## 2. Dominio y casos de uso (sin base)

- [x] 2.1 TDD: tests de `normalize_username` (minúsculas, largo 3 a 20, caracteres permitidos) y `validate_password` (8 a 128) en rojo, y `domain/users.py` con `User`, las constantes y los errores de dominio en verde.
- [x] 2.2 Crear los puertos (`UserRepository`, `PasswordHasher`, `SessionTokens` y `Clock`) y los fakes en memoria de `tests/fakes.py`. Verificar con pyright que cada fake cumple su puerto y que `tests/architecture` sigue en verde.
- [ ] 2.3 TDD: tests de `register_user` con fakes (crea la cuenta con el usuario en minúsculas y el hash, `UsernameTakenError` si ya existe, la contraseña nunca queda en el `User`) en rojo, y el caso de uso en verde.
- [ ] 2.4 TDD: tests de `authenticate` (credenciales correctas; usuario inexistente y contraseña incorrecta dan el mismo `InvalidCredentialsError`; con usuario inexistente igual se verifica contra el hash de relleno) en rojo, y el caso de uso en verde.
- [ ] 2.5 TDD: tests de `get_current_user` (token válido devuelve el usuario; vencido, alterado o de una cuenta borrada devuelve `None`) en rojo, y el caso de uso en verde.

## 3. Adaptadores de seguridad y persistencia

- [ ] 3.1 TDD: tests de `Argon2PasswordHasher` (el hash es distinto de la contraseña, `verify` correcto e incorrecto, hash de relleno) en rojo, y el adaptador con `anyio.to_thread.run_sync` en verde.
- [ ] 3.2 TDD: tests de `JwtSessionTokens` con un reloj fijo (lee lo que emite; vence a los 7 días según el reloj; rechaza un token alterado, uno firmado con otro secreto y uno con `alg: none`) en rojo, y el adaptador en verde. Agregar `SystemClock` con su test (devuelve una hora con zona UTC).
- [ ] 3.3 Crear `UserRecord` y la primera migración con `alembic revision --autogenerate -m "usuarios"`, revisada a mano. TDD: el test que compara los modelos con la base migrada, en rojo antes de la migración y en verde después. Verificar `alembic upgrade head` en `prestamos`.
- [ ] 3.4 TDD: tests de integración de `SqlAlchemyUserRepository` (`add` y las búsquedas; `UsernameTakenError` con un nombre repetido sin romper la transacción) en rojo, y el repositorio con savepoint en verde.

## 4. API de autenticación

- [ ] 4.1 TDD: tests del registro (201 con id y usuario en minúsculas, cookie `HttpOnly`, `SameSite=Lax`, 7 días y `Secure` según la config, sin token ni hash en el cuerpo; 422 por campo inválido; 422 con `role`; 409 sin distinguir mayúsculas; dos registros simultáneos dan 201 y 409) en rojo. Implementar la raíz de composición en `dependencies.py`, el handler de errores de dominio y `POST /api/auth/register` en verde.
- [ ] 4.2 TDD: tests del login (200 sin distinguir mayúsculas y con cookie; 401 con el mismo mensaje para usuario inexistente y contraseña incorrecta; un cuerpo `application/x-www-form-urlencoded` da 4xx) en rojo, y `POST /api/auth/login` en verde.
- [ ] 4.3 TDD: tests de la sesión (`GET /api/auth/me` 200 con cookie válida y sin rol en la respuesta; 401 sin cookie, con cookie alterada, con cookie vencida avanzando el reloj 7 días y con la cuenta borrada) en rojo. Implementar `get_current_user`, `CurrentUser`, `APIKeyCookie` y el router protegido en verde.
- [ ] 4.4 TDD: tests del logout (204 que borra la cookie, con sesión y sin ella; el request siguiente a `/me` da 401) en rojo, y `POST /api/auth/logout` en verde.
- [ ] 4.5 TDD: test que recorre las rutas de la app y falla si una no exige sesión y no está en la lista de públicas, probado primero con una ruta abierta agregada solo en el test (rojo) y después con la app real (verde). Verificar que `/api/health` sigue respondiendo 200 sin sesión.
- [ ] 4.6 TDD: tests del límite de intentos (el sexto login en un minuto da 429; el registro tiene su propio contador; pasada la ventana se vuelve a aceptar) en rojo, y la dependencia `auth_rate_limit` sobre `limits` en verde.
- [ ] 4.7 TDD: test con `capture_logs()` de que ningún evento de registro o login contiene la contraseña, y de que se emiten los eventos `auth`, en rojo, y los eventos en verde.
- [ ] 4.8 Documentar en el OpenAPI la cookie de sesión y las respuestas de error (401, 409, 422 y 429) de cada endpoint de autenticación. Verificar con un test sobre `/api/openapi.json` y a mano en `/api/docs`.
- [ ] 4.9 Escribir `docs/adr/0004-composicion-con-depends.md`: cómo se conectan dominio, casos de uso, puertos y adaptadores con `Depends`, y por qué no se usa un contenedor de inyección de dependencias.

## 5. Cliente de la API

- [ ] 5.1 Crear `prestamos.openapi_export`, las recetas `backend-openapi`, `frontend-api-generate` y `api-generate`, y el script `api:generate` del frontend. Versionar `backend/openapi.json` y `frontend/src/api/schema.d.ts`, y verificar que correr `just api-generate` dos veces no deja diferencias.
- [ ] 5.2 Crear `src/api/client.ts` con `openapi-fetch` y el rewrite de `/api` en `next.config.ts`, con `API_URL` en `frontend/.env.example`. Verificar con el backend levantado que `GET /api/health` responde a través del puerto 3000.

## 6. Frontend

- [ ] 6.1 TDD: tests de `resolveRedirect` (sin sesión a `/grupos` → `/ingresar?next=/grupos`, sin sesión a `/` → `/ingresar`, con sesión a `/ingresar` o `/registro` → `/`, el resto pasa) y de `safeNext` (`//ejemplo.com` y `https://...` → `/`) en rojo, y las funciones en verde. Después, `proxy.ts` con `jose` y `JWT_SECRET` en `frontend/.env.example`.
- [ ] 6.2 TDD: tests del formulario de registro con MSW (error de validación sin enviar, 409 en el campo usuario, 429 con su mensaje, éxito que redirige a `next`) en rojo, y la página `/registro` en verde.
- [ ] 6.3 TDD: tests del formulario de ingreso con MSW (401 como error general, 429 con su mensaje, éxito que redirige a `next`, el enlace a registro conserva `next`) en rojo, y la página `/ingresar` en verde.
- [ ] 6.4 TDD: tests del encabezado (muestra el usuario y "Salir"; "Salir" cierra la sesión y lleva a `/ingresar`) en rojo, y el encabezado en el layout en verde. Actualizar la página inicial y su test.

## 7. CI e integración

- [ ] 7.1 Agregar a la CI los pasos que regeneran `openapi.json` (job del backend) y `schema.d.ts` (job del frontend) y fallan con `git diff --exit-code`. Verificar en el PR que la CI termina en verde, y que se pone en rojo con un endpoint cambiado sin regenerar.
- [ ] 7.2 Probar a mano el flujo completo con los dos servidores y la base: abrir `/` sin sesión (redirige), registrarse, salir, ingresar con `next`, entrar a `/ingresar` con sesión (redirige) y el sexto login fallido (429). Revisar que el backend vea la IP del cliente y no la de Next.
- [ ] 7.3 Actualizar `CLAUDE.md` (`api-generate`, cómo marcar una ruta pública, `CurrentUser`, fixtures de base, reloj) y el `README.md`. Correr `openspec validate autenticacion --strict` y `just check`.

## Workflow follow-up

- Archivar el cambio con `/openspec-archive-change` en esta rama.
- Abrir el PR hacia `main` con `Closes #2`, mergear sin squash con la CI en verde y mover el issue a "Hecho".
- Dejar el resumen del backend del cambio.
