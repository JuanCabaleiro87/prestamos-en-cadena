## MODIFIED Requirements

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
