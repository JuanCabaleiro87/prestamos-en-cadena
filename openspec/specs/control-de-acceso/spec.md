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

### Requirement: Grupo invisible para quien no es miembro

Para quien no es miembro de un grupo, el grupo SHALL no existir: toda ruta del grupo MUST responder 404, igual que para un grupo inexistente, así no se revela qué grupos existen.

#### Scenario: No miembro

- **WHEN** un usuario pide el detalle de un grupo del que no es miembro
- **THEN** la respuesta es 404, la misma que para un grupo que no existe

#### Scenario: No miembro intenta administrar

- **WHEN** un usuario que no es miembro intenta invitar a alguien a un grupo
- **THEN** la respuesta es 404

#### Scenario: Miembro quitado

- **WHEN** un usuario que fue quitado de un grupo pide su detalle
- **THEN** la respuesta es 404

### Requirement: Acciones reservadas al administrador

Un miembro SHALL poder ver su grupo y salir de él. Editar el grupo, buscar e invitar usuarios, ver y cancelar invitaciones y quitar miembros MUST estar reservado al administrador, y un miembro común que lo intente MUST recibir 403.

#### Scenario: Miembro común intenta administrar

- **WHEN** un miembro común intenta editar el grupo, invitar a alguien o quitar a otro miembro
- **THEN** la respuesta es 403 con un mensaje de que solo el administrador puede hacerlo

#### Scenario: Miembro común ve su grupo

- **WHEN** un miembro común pide el detalle de su grupo
- **THEN** la respuesta es 200 con el detalle

### Requirement: Objeto invisible para quien no lo puede ver

Un objeto SHALL ser visible solo para su dueño y para los miembros del grupo en el que está. Para cualquier otro usuario, toda ruta del objeto MUST responder 404, igual que para un objeto inexistente.

#### Scenario: Objeto de un grupo ajeno

- **WHEN** un usuario pide el detalle de un objeto que está en un grupo del que no es miembro
- **THEN** la respuesta es 404, la misma que para un objeto que no existe

#### Scenario: Objeto sin grupo de otro

- **WHEN** un usuario pide el detalle de un objeto sin grupo que no es suyo
- **THEN** la respuesta es 404

#### Scenario: Objeto de un grupo del que salió

- **WHEN** un usuario que salió de un grupo pide el detalle de un objeto que sigue en ese grupo
- **THEN** la respuesta es 404

### Requirement: Acciones reservadas al dueño del objeto

Editar un objeto, cambiarlo de grupo, quitarlo del grupo, eliminarlo y reclamarlo MUST estar reservado a su dueño (RN-09), también frente al administrador del grupo (RN-05). Un miembro del grupo del objeto que lo intente MUST recibir 403.

#### Scenario: Miembro intenta editar un objeto ajeno

- **WHEN** un miembro del grupo de un objeto que no es suyo intenta editarlo, cambiarlo de grupo o eliminarlo
- **THEN** la respuesta es 403 con un mensaje de que solo el dueño puede hacerlo, y el objeto queda como estaba

#### Scenario: El administrador intenta eliminar un objeto ajeno

- **WHEN** el administrador de un grupo intenta eliminar el objeto de otro miembro de ese grupo
- **THEN** la respuesta es 403 y el objeto no se elimina

#### Scenario: Quien lo tiene intenta reclamarlo

- **WHEN** quien tiene un objeto ajeno intenta reclamarlo
- **THEN** la respuesta es 403 y el objeto no queda reclamado

### Requirement: Pedido invisible para quien no participa

Un pedido SHALL ser visible solo para quien lo hizo, quien tenía el objeto al pedirlo y el dueño del objeto. Para cualquier otro usuario, incluido el administrador del grupo, toda ruta del pedido MUST responder 404, igual que para un pedido inexistente.

#### Scenario: Pedido ajeno

- **WHEN** un miembro del grupo que no participa de un pedido intenta verlo, aprobarlo o cancelarlo
- **THEN** la respuesta es 404, la misma que para un pedido que no existe

#### Scenario: El administrador del grupo

- **WHEN** el administrador del grupo, que no participa del pedido, intenta cancelarlo
- **THEN** la respuesta es 404 y el pedido no cambia

### Requirement: Acciones de cada participante del pedido

Cada acción sobre un pedido MUST estar reservada a sus responsables: aprobar y rechazar, a quien tiene el objeto y al dueño cuando hace falta su aprobación; confirmar la entrega, a quien lo pidió; cancelar, a los tres. Un participante que intente una acción que no le corresponde MUST recibir 403.

#### Scenario: Quien pidió intenta aprobar

- **WHEN** quien hizo un pedido intenta aprobarlo
- **THEN** la respuesta es 403 con un mensaje de que esa acción no le corresponde, y el pedido no cambia

#### Scenario: Quien tiene el objeto intenta confirmar

- **WHEN** quien tiene el objeto intenta confirmar la entrega de un pedido aprobado
- **THEN** la respuesta es 403, porque la confirma quien lo recibe

#### Scenario: El dueño sin aprobación pendiente

- **WHEN** el dueño intenta aprobar un traspaso de un objeto con `consultar` falso
- **THEN** la respuesta es 403, porque su aprobación no hace falta

### Requirement: Devolver le corresponde a quien tiene el objeto

Devolver un objeto MUST estar reservado a quien lo tiene (RN-25). Un usuario que puede ver el objeto pero no lo tiene, incluidos el dueño y el administrador del grupo, MUST recibir 403 si intenta devolverlo; para quien no lo puede ver, MUST responder 404.

#### Scenario: Otro miembro intenta devolverlo

- **WHEN** un miembro del grupo que no tiene el objeto intenta devolverlo
- **THEN** la respuesta es 403 con un mensaje de que solo quien lo tiene puede devolverlo

#### Scenario: Quien no ve el objeto

- **WHEN** un usuario que no es miembro del grupo del objeto intenta devolverlo
- **THEN** la respuesta es 404

### Requirement: Cadena reservada al dueño

La cadena de custodia de un objeto MUST estar reservada a su dueño (RN-29a). Un miembro del grupo del objeto que la pida, incluido el administrador, MUST recibir 403; quien no puede ver el objeto, 404.

#### Scenario: Un miembro pide la cadena

- **WHEN** un miembro del grupo pide la cadena de un objeto de otro
- **THEN** la respuesta es 403 con un mensaje de que solo el dueño puede verla

#### Scenario: Quien no ve el objeto

- **WHEN** un usuario que no es miembro del grupo pide la cadena de un objeto
- **THEN** la respuesta es 404
