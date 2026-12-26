# control-de-acceso Specification

## Purpose

Define qué rutas del backend y qué páginas del frontend exigen sesión, y deja establecido que los permisos dependen de la relación del usuario con cada recurso y no de roles globales.

## Requirements

### Requirement: Todo exige sesión salvo lo público

Toda ruta del backend SHALL exigir sesión, salvo las públicas: salud, documentación de la API, registro, inicio de sesión y cierre de sesión. Una ruta nueva MUST quedar protegida si no se la declara pública, y la suite de tests MUST fallar si una ruta queda sin protección sin estar en la lista de públicas.

#### Scenario: Sin sesión

- **WHEN** un request sin sesión llega a una ruta que no es pública
- **THEN** la respuesta es 401 con un mensaje que pide iniciar sesión

#### Scenario: Ruta pública

- **WHEN** un request sin sesión llega a `GET /api/health`
- **THEN** la respuesta es 200

#### Scenario: Ruta nueva sin protección

- **WHEN** se agrega a la app una ruta que no exige sesión y no está en la lista de públicas
- **THEN** la suite de tests falla indicando esa ruta

### Requirement: Sin roles globales

Las cuentas SHALL NOT tener roles globales: ninguna cuenta tiene permisos especiales sobre toda la app. Los permisos MUST decidirse por la relación del usuario con cada recurso (miembro o administrador de un grupo, dueño o tenedor de un objeto).

#### Scenario: Datos de la cuenta

- **WHEN** un usuario con sesión consulta el usuario actual
- **THEN** la respuesta no incluye ningún rol ni permiso

### Requirement: Protección de páginas en el frontend

El frontend SHALL llevar a `/ingresar` a quien entra sin sesión a cualquier página salvo `/ingresar` y `/registro`, conservando la página pedida como destino de vuelta. A quien entra con la sesión iniciada a `/ingresar` o `/registro` MUST llevarlo a la página inicial.

#### Scenario: Página sin sesión

- **WHEN** alguien sin sesión abre `/grupos`
- **THEN** se lo lleva a `/ingresar?next=/grupos` y, al iniciar sesión, vuelve a `/grupos`

#### Scenario: Página inicial sin sesión

- **WHEN** alguien sin sesión abre `/`
- **THEN** se lo lleva a `/ingresar`

#### Scenario: Ingresar con la sesión ya iniciada

- **WHEN** alguien con sesión abre `/ingresar` o `/registro`
- **THEN** se lo lleva a la página inicial

#### Scenario: Sesión vencida en el navegador

- **WHEN** alguien abre una página con una cookie de sesión vencida o alterada
- **THEN** se lo trata como sin sesión y se lo lleva a `/ingresar`
