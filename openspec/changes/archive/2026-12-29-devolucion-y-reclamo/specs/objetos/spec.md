## MODIFIED Requirements

### Requirement: Mis objetos

Un usuario con sesión SHALL poder listar sus objetos, ordenados por nombre, cada uno con su categoría, su estado, si está reclamado, quién lo tiene y el grupo en el que está, si está en alguno. Los objetos de otros usuarios y los eliminados MUST NOT aparecer.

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

El dueño de un objeto y los miembros del grupo en el que está SHALL poder ver su detalle: nombre, descripción, categoría, imagen, `consultar`, estado, si está reclamado, dueño, quién lo tiene, grupo y las acciones que el usuario puede hacer con él (pedirlo, devolverlo o reclamarlo). Un objeto eliminado MUST responder 404, igual que uno inexistente.

#### Scenario: El dueño ve su objeto

- **WHEN** el dueño pide el detalle de su objeto sin grupo
- **THEN** recibe el detalle completo, y quien lo tiene es él

#### Scenario: Un miembro del grupo ve el objeto

- **WHEN** un miembro del grupo de un objeto pide su detalle
- **THEN** recibe el detalle, con el nombre de usuario del dueño y de quien lo tiene

#### Scenario: Objeto eliminado

- **WHEN** alguien pide el detalle de un objeto eliminado
- **THEN** la respuesta es 404

#### Scenario: Acciones del objeto

- **WHEN** quien tiene un objeto ajeno pide su detalle
- **THEN** entre las acciones está devolverlo, y no pedirlo ni reclamarlo

### Requirement: Eliminar un objeto

El dueño SHALL poder eliminar su objeto solo cuando está disponible (RN-11). La eliminación MUST ser lógica: el objeto deja de aparecer en todos los listados y no se puede ver, editar ni pedir, pero su cadena de custodia queda guardada (RN-28).

#### Scenario: Eliminación

- **WHEN** el dueño elimina su objeto disponible
- **THEN** la respuesta es 204 y el objeto ya no aparece en sus objetos ni en el listado de su grupo

#### Scenario: Eliminar un objeto que ya se prestó

- **WHEN** el dueño elimina un objeto disponible que le devolvieron
- **THEN** la respuesta es 204, y los eventos de su cadena de custodia siguen guardados

#### Scenario: Eliminar un objeto que no tiene el dueño

- **WHEN** el dueño intenta eliminar un objeto que no está disponible
- **THEN** la respuesta es 409 con un mensaje de que primero tiene que volver a sus manos, y el objeto no se elimina

### Requirement: Objetos del grupo

Un miembro SHALL poder ver el listado de los objetos del grupo, de todos sus miembros (incluidos los suyos), ordenados por nombre, cada uno con su categoría, su imagen, su dueño, su estado, si está reclamado, quién lo tiene ahora y `consultar` (RN-16). Los objetos eliminados MUST NOT aparecer.

#### Scenario: Listado del grupo

- **WHEN** un miembro pide los objetos de un grupo con objetos de dos miembros
- **THEN** recibe todos, ordenados por nombre, cada uno con el nombre de usuario de su dueño, su estado y quién lo tiene

#### Scenario: Objeto prestado en el listado

- **WHEN** un miembro pide los objetos de un grupo con un objeto prestado
- **THEN** ese objeto aparece prestado, con quien lo tiene ahora, que no es su dueño

#### Scenario: Objetos sin grupo u otro grupo

- **WHEN** un miembro pide los objetos de un grupo
- **THEN** no aparecen los objetos sin grupo ni los de otros grupos, aunque sean de miembros de este
