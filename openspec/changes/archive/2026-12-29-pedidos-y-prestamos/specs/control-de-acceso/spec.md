# control-de-acceso

## ADDED Requirements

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
