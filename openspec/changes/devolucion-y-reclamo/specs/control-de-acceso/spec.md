## ADDED Requirements

### Requirement: Devolver le corresponde a quien tiene el objeto

Devolver un objeto MUST estar reservado a quien lo tiene (RN-25). Un usuario que puede ver el objeto pero no lo tiene, incluidos el dueño y el administrador del grupo, MUST recibir 403 si intenta devolverlo; para quien no lo puede ver, MUST responder 404.

#### Scenario: Otro miembro intenta devolverlo

- **WHEN** un miembro del grupo que no tiene el objeto intenta devolverlo
- **THEN** la respuesta es 403 con un mensaje de que solo quien lo tiene puede devolverlo

#### Scenario: Quien no ve el objeto

- **WHEN** un usuario que no es miembro del grupo del objeto intenta devolverlo
- **THEN** la respuesta es 404

## MODIFIED Requirements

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
