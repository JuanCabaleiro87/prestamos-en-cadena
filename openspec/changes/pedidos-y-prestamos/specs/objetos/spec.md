# objetos

## ADDED Requirements

### Requirement: Mover o eliminar frente a un pedido simultáneo

Cambiar de grupo, quitar del grupo o eliminar un objeto MUST quedar ordenado con un pedido que llega al mismo tiempo: o el pedido prospera y la otra acción recibe 409 (RN-11), o la otra acción prospera y el pedido no encuentra el objeto.

#### Scenario: Eliminar y pedir al mismo tiempo

- **WHEN** el dueño elimina su objeto disponible al mismo tiempo que un miembro lo pide
- **THEN** o la eliminación recibe 204 y el pedido 404, o el pedido recibe 201 y la eliminación 409, y nunca queda un pedido sobre un objeto eliminado

## MODIFIED Requirements

### Requirement: Mis objetos

Un usuario con sesión SHALL poder listar sus objetos, ordenados por nombre, cada uno con su categoría, su estado, quién lo tiene y el grupo en el que está, si está en alguno. Los objetos de otros usuarios y los eliminados MUST NOT aparecer.

#### Scenario: Listado propio

- **WHEN** un usuario con un objeto en un grupo y otro sin grupo pide sus objetos
- **THEN** recibe los dos, ordenados por nombre, con el nombre del grupo del primero y sin grupo el segundo

#### Scenario: Objeto prestado

- **WHEN** un usuario con un objeto prestado pide sus objetos
- **THEN** ese objeto aparece prestado, con el nombre de usuario de quien lo tiene

#### Scenario: Sin objetos

- **WHEN** un usuario sin objetos pide sus objetos
- **THEN** recibe una lista vacía

### Requirement: Ver un objeto

El dueño de un objeto y los miembros del grupo en el que está SHALL poder ver su detalle: nombre, descripción, categoría, imagen, `consultar`, estado, dueño, quién lo tiene y grupo. Un objeto eliminado MUST responder 404, igual que uno inexistente.

#### Scenario: El dueño ve su objeto

- **WHEN** el dueño pide el detalle de su objeto sin grupo
- **THEN** recibe el detalle completo, y quien lo tiene es él

#### Scenario: Un miembro del grupo ve el objeto

- **WHEN** un miembro del grupo de un objeto pide su detalle
- **THEN** recibe el detalle, con el nombre de usuario del dueño y de quien lo tiene

#### Scenario: Objeto eliminado

- **WHEN** alguien pide el detalle de un objeto eliminado
- **THEN** la respuesta es 404

### Requirement: Eliminar un objeto

El dueño SHALL poder eliminar su objeto solo cuando está disponible (RN-11). La eliminación MUST ser lógica: el objeto deja de aparecer en todos los listados y no se puede ver, editar ni pedir, pero su cadena de custodia queda guardada (RN-28).

#### Scenario: Eliminación

- **WHEN** el dueño elimina su objeto disponible
- **THEN** la respuesta es 204 y el objeto ya no aparece en sus objetos ni en el listado de su grupo

#### Scenario: Eliminar un objeto que ya se prestó

- **WHEN** el dueño elimina un objeto disponible que antes estuvo prestado
- **THEN** la respuesta es 204, y los eventos de su cadena de custodia siguen guardados

#### Scenario: Eliminar un objeto que no tiene el dueño

- **WHEN** el dueño intenta eliminar un objeto que no está disponible
- **THEN** la respuesta es 409 con un mensaje de que primero tiene que volver a sus manos, y el objeto no se elimina

### Requirement: Objetos del grupo

Un miembro SHALL poder ver el listado de los objetos del grupo, de todos sus miembros (incluidos los suyos), ordenados por nombre, cada uno con su categoría, su imagen, su dueño, su estado, quién lo tiene ahora y `consultar` (RN-16). Los objetos eliminados MUST NOT aparecer.

#### Scenario: Listado del grupo

- **WHEN** un miembro pide los objetos de un grupo con objetos de dos miembros
- **THEN** recibe todos, ordenados por nombre, cada uno con el nombre de usuario de su dueño, su estado y quién lo tiene

#### Scenario: Objeto prestado en el listado

- **WHEN** un miembro pide los objetos de un grupo con un objeto prestado
- **THEN** ese objeto aparece prestado, con quien lo tiene ahora, que no es su dueño

#### Scenario: Objetos sin grupo u otro grupo

- **WHEN** un miembro pide los objetos de un grupo
- **THEN** no aparecen los objetos sin grupo ni los de otros grupos, aunque sean de miembros de este

### Requirement: Objetos en la página del grupo

La página de cada grupo SHALL mostrar los objetos del grupo, cada uno con un enlace a su página.

#### Scenario: Objetos en la página del grupo

- **WHEN** un miembro abre la página de un grupo con objetos
- **THEN** ve cada objeto con su imagen (si tiene), su categoría, su dueño y su estado

#### Scenario: Quién lo tiene en la página del grupo

- **WHEN** un miembro abre la página de un grupo con un objeto prestado
- **THEN** ve, junto al objeto, quién lo tiene ahora

#### Scenario: Grupo sin objetos

- **WHEN** un miembro abre la página de un grupo sin objetos
- **THEN** ve un mensaje de que todavía nadie cargó objetos en el grupo
