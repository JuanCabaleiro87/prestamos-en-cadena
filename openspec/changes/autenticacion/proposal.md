# Proposal

## Why

Todo lo que viene después (grupos, objetos, préstamos) necesita saber quién hace cada pedido: sin cuentas no hay dueños, miembros ni tenedores. Este cambio crea las cuentas con usuario y contraseña (RN-01) y la sesión, y deja la base de la autorización por recurso, sin roles globales (RN-02).

## What Changes

- Registro con usuario (3 a 20 caracteres: letras, números y guión bajo, único sin distinguir mayúsculas) y contraseña (8 a 128 caracteres, sin reglas de composición). La contraseña se guarda solo como hash de argon2, calculado fuera del event loop.
- Inicio de sesión que responde igual, y en un tiempo comparable, si el usuario no existe o si la contraseña es incorrecta.
- Sesión en un JWT de 7 días dentro de una cookie httpOnly (`SameSite=Lax`, `Secure` configurable), sin refresh token. El vencimiento se calcula con el reloj inyectable, que se crea en este cambio.
- Endpoints `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout` y `GET /api/auth/me`. El usuario actual se lee de la base en cada request.
- Límite de 5 intentos por minuto en el login y en el registro, además del límite general.
- Toda ruta del backend exige sesión salvo las públicas (salud, documentación, registro, inicio y cierre de sesión), y un test verifica que ninguna ruta nueva quede abierta por error. La cuenta no tiene rol: los permisos se van a decidir por la relación con cada recurso.
- Primera migración de Alembic (tabla de usuarios) y tests de integración contra la base real, con las migraciones aplicadas.
- Cliente de la API generado desde el OpenAPI (`openapi-typescript` + `openapi-fetch`), con una verificación en la CI de que esté al día, y rewrite de `/api` en Next para que el navegador hable con un solo origen.
- Frontend: pantallas `/ingresar` y `/registro` con validación, un encabezado con el usuario y el botón para salir, y protección de todas las páginas con el proxy de Next (sin sesión se va a `/ingresar`).

## Capabilities

### New Capabilities

- `autenticacion`: cuentas con usuario y contraseña, inicio y cierre de sesión, la cookie de sesión, el usuario actual y las pantallas de registro e ingreso.
- `control-de-acceso`: qué rutas y páginas exigen sesión, la ausencia de roles globales y la base sobre la que los próximos cambios agregan la autorización por recurso.

### Modified Capabilities

- `entorno-de-desarrollo`: se agrega el requisito de que el cliente de la API generado esté versionado y al día, verificado por la CI.

## Impact

- **Backend:** primer código de dominio (`domain/`), casos de uso (`application/`), puertos (`ports/`) y adaptadores de persistencia, seguridad y HTTP. Variables nuevas: `JWT_SECRET`, `SESSION_COOKIE_SECURE` y `AUTH_RATE_LIMIT`. Dependencia explícita de `limits` (ya instalada como dependencia de slowapi).
- **Base de datos:** primera migración (`users`).
- **Frontend:** `jose` como dependencia nueva, variables `API_URL` y `JWT_SECRET`, cliente generado en `src/api/`, `proxy.ts` y las pantallas nuevas.
- **CI:** los tests del backend corren con las migraciones aplicadas, y se verifica que `backend/openapi.json` y el cliente generado estén al día.
- **Docs:** ADR 0004 sobre cómo se conectan las capas de la arquitectura hexagonal con las dependencias de FastAPI. `CLAUDE.md` y `README.md` se actualizan.
