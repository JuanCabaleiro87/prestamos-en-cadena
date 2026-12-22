# salud-del-servicio Specification

## Purpose

Define cómo el backend informa si está funcionando, y las protecciones que aplica a toda la API: headers de seguridad, rate limiting, registro de cada request y documentación OpenAPI.

## Requirements

### Requirement: Health check con verificación de la base

El backend SHALL responder `GET /api/health` sin exigir sesión, verificando que puede consultar la base de datos. Si la base responde, MUST devolver 200 con `{"status": "ok", "database": "ok"}`; si no, MUST devolver 503 con `{"status": "error", "database": "error"}`, sin exponer detalles del error.

#### Scenario: Servicio y base funcionando

- **WHEN** un cliente pide `GET /api/health` con la base disponible
- **THEN** recibe 200 con `{"status": "ok", "database": "ok"}`

#### Scenario: Base caída

- **WHEN** un cliente pide `GET /api/health` y la base no responde
- **THEN** recibe 503 con `{"status": "error", "database": "error"}` y el cuerpo no incluye el mensaje de la excepción ni la cadena de conexión

### Requirement: Headers de seguridad en toda respuesta

Toda respuesta de la API SHALL incluir headers de seguridad: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` y una `Content-Security-Policy` restrictiva.

#### Scenario: Headers en el health check

- **WHEN** un cliente pide `GET /api/health`
- **THEN** la respuesta incluye `X-Content-Type-Options: nosniff` y `X-Frame-Options: DENY`

#### Scenario: Headers en una ruta inexistente

- **WHEN** un cliente pide una ruta que no existe
- **THEN** recibe 404 y la respuesta también incluye los headers de seguridad

### Requirement: Rate limiting global

La API SHALL limitar la cantidad de requests por cliente en una ventana de tiempo, con un límite configurable por variable de entorno. Al superarlo, MUST responder 429.

#### Scenario: Cliente que supera el límite

- **WHEN** un cliente hace más requests que el límite configurado dentro de la ventana
- **THEN** los requests que exceden el límite reciben 429

### Requirement: Registro estructurado de cada request

El backend SHALL registrar cada request como un evento estructurado en JSON, con método, ruta, código de respuesta y duración. Los registros MUST NOT incluir cookies, el header `Authorization` ni cuerpos de request.

#### Scenario: Request registrado

- **WHEN** un cliente pide `GET /api/health`
- **THEN** se emite un evento con el método `GET`, la ruta `/api/health`, el código 200 y la duración en milisegundos

### Requirement: Documentación OpenAPI

El backend SHALL publicar su especificación OpenAPI en `/api/openapi.json` y la documentación interactiva en `/api/docs`.

#### Scenario: Especificación disponible

- **WHEN** un cliente pide `GET /api/openapi.json`
- **THEN** recibe un documento OpenAPI que incluye la ruta `/api/health`
