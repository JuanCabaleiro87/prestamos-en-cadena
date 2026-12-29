# pedidos Specification

## Purpose

Permite que los miembros de un grupo se pidan los objetos entre sí, con las aprobaciones que hagan falta, y que cada objeto pase de mano en mano, sin volver al dueño, recién cuando quien lo recibe confirma que lo tiene.

## Requirements

### Requirement: Pedir un objeto

Un miembro del grupo de un objeto SHALL poder pedirlo (RN-17). El pedido MUST quedar dirigido a quien tiene el objeto en ese momento, sea el dueño o no (RN-19), y el objeto MUST pasar a "en traspaso" (RN-19a). Un objeto MUST NOT poder pedirse si está en traspaso o reclamado (RN-18), si es de quien lo pide o si quien lo pide ya lo tiene (S-09).

#### Scenario: Pedido de un objeto disponible

- **WHEN** un miembro pide un objeto disponible de otro miembro del grupo
- **THEN** la respuesta es 201 con el pedido pendiente, dirigido al dueño, y el objeto queda en traspaso

#### Scenario: Pedido en cadena

- **WHEN** un miembro pide un objeto prestado que tiene otro miembro que no es el dueño
- **THEN** el pedido queda dirigido a quien lo tiene, y el objeto queda en traspaso, todavía a su nombre

#### Scenario: Objeto ya pedido

- **WHEN** un miembro pide un objeto que está en traspaso
- **THEN** la respuesta es 409 con un mensaje de que ya lo pidió otra persona, y el pedido existente no cambia

#### Scenario: Objeto propio

- **WHEN** el dueño pide su propio objeto
- **THEN** la respuesta es 409 con un mensaje de que el objeto ya es suyo

#### Scenario: Objeto que ya tiene

- **WHEN** un miembro pide el objeto que tiene en su poder
- **THEN** la respuesta es 409 con un mensaje de que ya lo tiene

#### Scenario: Dos pedidos al mismo tiempo

- **WHEN** dos miembros piden el mismo objeto disponible al mismo tiempo
- **THEN** uno recibe 201 y el otro 409, y el objeto tiene un solo pedido activo

#### Scenario: Objeto reclamado

- **WHEN** un miembro pide un objeto que su dueño reclamó
- **THEN** la respuesta es 409 con un mensaje de que su dueño lo reclamó y solo puede volver a él

### Requirement: Aprobaciones del pedido

Quien tiene el objeto SHALL aprobar o rechazar cada pedido (RN-19). Si quien lo tiene no es el dueño y `consultar` es verdadero, el dueño MUST aprobarlo también (RN-20). Las dos aprobaciones MUST poder darse en cualquier orden, y el pedido MUST quedar aprobado cuando están todas las necesarias (RN-20a). Cuando el dueño tiene el objeto, su aprobación como quien lo tiene MUST alcanzar.

#### Scenario: El dueño aprueba su objeto

- **WHEN** el dueño, que tiene el objeto, aprueba el pedido
- **THEN** el pedido queda aprobado, esperando la entrega

#### Scenario: Traspaso sin consultar

- **WHEN** quien tiene un objeto ajeno con `consultar` falso aprueba el pedido
- **THEN** el pedido queda aprobado sin pasar por el dueño

#### Scenario: Aprobaciones en paralelo

- **WHEN** en un traspaso de un objeto con `consultar` verdadero el dueño aprueba primero y quien lo tiene después
- **THEN** el pedido queda pendiente tras la primera aprobación y aprobado tras la segunda

#### Scenario: Cambiar `consultar` con un pedido en curso

- **WHEN** el dueño desmarca `consultar` mientras su objeto tiene un traspaso en cadena pendiente de su aprobación
- **THEN** el pedido sigue necesitando su aprobación, porque eso se decide al pedir

#### Scenario: Aprobar dos veces

- **WHEN** quien ya aprobó un pedido intenta aprobarlo o rechazarlo otra vez
- **THEN** la respuesta es 409 con un mensaje de que ya respondió

#### Scenario: Rechazo

- **WHEN** quien tiene el objeto o el dueño cuya aprobación falta rechaza el pedido
- **THEN** el pedido queda rechazado y el objeto vuelve a su estado anterior, con quien lo tenía (RN-20)

#### Scenario: Responder un pedido que ya no está pendiente

- **WHEN** alguien aprueba o rechaza un pedido ya aprobado, rechazado, cancelado o completado
- **THEN** la respuesta es 409 y el pedido no cambia

### Requirement: Confirmar la entrega

Con el pedido aprobado, quien lo pidió SHALL confirmar que recibió el objeto (RN-22). Recién entonces el objeto MUST cambiar de mano: queda prestado, a nombre de quien lo recibió, y se registra el cambio en la cadena de custodia. Mientras no se confirma, el objeto MUST seguir a nombre de quien lo tenía (RN-21).

#### Scenario: Entrega confirmada

- **WHEN** quien pidió un objeto con el pedido aprobado confirma que lo recibió
- **THEN** el pedido queda completado, el objeto queda prestado y lo tiene quien lo pidió

#### Scenario: Confirmar antes de las aprobaciones

- **WHEN** quien pidió un objeto intenta confirmar la entrega con el pedido todavía pendiente
- **THEN** la respuesta es 409 con un mensaje de que faltan aprobaciones, y el objeto sigue con quien lo tenía

### Requirement: Cancelar un traspaso

El dueño, quien tiene el objeto y quien lo pidió SHALL poder cancelar el traspaso mientras está pendiente o aprobado (RN-23a). Al cancelarse, el objeto MUST volver a su estado anterior, con quien lo tenía.

#### Scenario: Cancelación antes de las aprobaciones

- **WHEN** quien pidió un objeto disponible cancela su pedido pendiente
- **THEN** el pedido queda cancelado y el objeto vuelve a estar disponible

#### Scenario: Cancelación después de las aprobaciones

- **WHEN** el dueño cancela un traspaso en cadena ya aprobado
- **THEN** el pedido queda cancelado y el objeto vuelve a estar prestado, con quien lo tenía

#### Scenario: Cancelar un traspaso terminado

- **WHEN** alguien intenta cancelar un pedido rechazado, cancelado o completado
- **THEN** la respuesta es 409 y el pedido no cambia

#### Scenario: Cancelación y confirmación al mismo tiempo

- **WHEN** quien tiene el objeto cancela el traspaso al mismo tiempo que quien lo pidió confirma la entrega
- **THEN** solo una de las dos acciones tiene efecto, la otra recibe 409, y el objeto queda en un estado válido

### Requirement: Mis traspasos en curso

Un usuario SHALL poder listar los pedidos pendientes y aprobados en los que participa (como quien pidió, quien tiene el objeto o su dueño), del más nuevo al más viejo. Cada pedido MUST incluir su tipo (pedido o devolución), el objeto, las tres personas, su estado, qué aprobaciones hacen falta y cuáles se dieron, y las acciones que el usuario puede hacer en él.

#### Scenario: Pedido recibido

- **WHEN** el dueño de un objeto disponible que fue pedido lista sus traspasos
- **THEN** ve el pedido con las acciones de aprobar, rechazar y cancelar

#### Scenario: Pedido hecho

- **WHEN** quien pidió un objeto lista sus traspasos con el pedido pendiente
- **THEN** ve el pedido solo con la acción de cancelar, y al quedar aprobado, también la de confirmar la entrega

#### Scenario: Traspasos terminados

- **WHEN** un usuario lista sus traspasos
- **THEN** no aparecen los pedidos rechazados, cancelados ni completados

#### Scenario: Devolución en curso

- **WHEN** el dueño de un objeto que le están devolviendo lista sus traspasos
- **THEN** ve la devolución, de tipo devolución, con las acciones de confirmar que lo recibió y de cancelar

### Requirement: Página de pedidos

El frontend SHALL tener una página "Pedidos" con los traspasos en curso del usuario, cada uno con sus botones de acción. Cancelar y rechazar MUST pedir una confirmación. El encabezado MUST tener un enlace a "Pedidos" con la cantidad de pedidos que esperan una respuesta o una confirmación del usuario. La página del objeto MUST tener el botón "Pedir prestado" cuando el usuario puede pedirlo.

#### Scenario: Pedir desde el frontend

- **WHEN** un miembro abre la página de un objeto disponible de otro y lo pide
- **THEN** el objeto se muestra en traspaso y el pedido aparece en su página de pedidos

#### Scenario: Objeto que no se puede pedir

- **WHEN** un miembro abre la página de un objeto en traspaso, o reclamado, o de uno propio, o de uno que ya tiene
- **THEN** no ve el botón "Pedir prestado"

#### Scenario: Llegar tarde

- **WHEN** un miembro pide un objeto que otra persona pidió un instante antes
- **THEN** ve el mensaje de que ya fue pedido, y el objeto se muestra en traspaso

#### Scenario: Responder desde la página de pedidos

- **WHEN** quien tiene un objeto aprueba un pedido en la página de pedidos
- **THEN** el pedido muestra que espera la entrega, y el contador del encabezado baja

#### Scenario: Sin pedidos

- **WHEN** un usuario sin traspasos en curso abre la página de pedidos
- **THEN** ve un mensaje de que no tiene pedidos en curso
