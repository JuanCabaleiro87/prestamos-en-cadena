# Spec Delta

## ADDED Requirements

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
