## MODIFIED Requirements

### Requirement: Registro de cambios de mano

Cada entrega confirmada, devoluciones incluidas, SHALL agregar un evento a la cadena de custodia del objeto, con quién lo tenía, quién lo recibió, el pedido que lo originó y el momento de la confirmación, tomado del reloj de la app (RN-22, RN-27). Ninguna otra acción MUST agregar eventos: un pedido rechazado o cancelado no deja rastro en la cadena.

#### Scenario: Primer préstamo

- **WHEN** quien pidió un objeto disponible confirma que lo recibió
- **THEN** la cadena del objeto tiene un evento del dueño a quien lo recibió, con la hora de la confirmación

#### Scenario: Traspaso en cadena

- **WHEN** un objeto prestado pasa a un tercero y este confirma que lo recibió
- **THEN** la cadena suma un segundo evento, de quien lo tenía al tercero, y el primero queda igual

#### Scenario: Pedido cancelado

- **WHEN** un traspaso se cancela o se rechaza
- **THEN** la cadena del objeto no cambia

#### Scenario: Devolución

- **WHEN** el dueño confirma que recibió un objeto devuelto
- **THEN** la cadena suma un evento de quien lo tenía al dueño

### Requirement: Quién tiene el objeto

Quién tiene un objeto SHALL deducirse de su cadena de custodia: es quien lo recibió en el último evento, o su dueño si la cadena está vacía (RN-28). Mientras el objeto está en traspaso, MUST seguir a nombre de quien lo tenía (RN-21).

#### Scenario: Objeto nuevo

- **WHEN** se crea un objeto
- **THEN** lo tiene su dueño

#### Scenario: Después de un traspaso

- **WHEN** se confirma la entrega de un objeto a un miembro
- **THEN** lo tiene ese miembro, aunque el dueño siga siendo el mismo

#### Scenario: Después de una devolución

- **WHEN** el dueño confirma que recibió su objeto devuelto
- **THEN** lo tiene el dueño, aunque la cadena no esté vacía
