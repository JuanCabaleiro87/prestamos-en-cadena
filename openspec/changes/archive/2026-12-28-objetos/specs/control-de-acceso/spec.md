# control-de-acceso

## ADDED Requirements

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

Editar un objeto, cambiarlo de grupo, quitarlo del grupo y eliminarlo MUST estar reservado a su dueño (RN-09), también frente al administrador del grupo (RN-05). Un miembro del grupo del objeto que lo intente MUST recibir 403.

#### Scenario: Miembro intenta editar un objeto ajeno

- **WHEN** un miembro del grupo de un objeto que no es suyo intenta editarlo, cambiarlo de grupo o eliminarlo
- **THEN** la respuesta es 403 con un mensaje de que solo el dueño puede hacerlo, y el objeto queda como estaba

#### Scenario: El administrador intenta eliminar un objeto ajeno

- **WHEN** el administrador de un grupo intenta eliminar el objeto de otro miembro de ese grupo
- **THEN** la respuesta es 403 y el objeto no se elimina
