# cadena-de-custodia Specification

## Purpose

Registra cada cambio de mano de un objeto en un historial inmutable, del que se deduce quién lo tiene en cada momento.

## Requirements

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

### Requirement: Historial inmutable

Los eventos de la cadena de custodia MUST NOT poder editarse ni borrarse (RN-28), tampoco al eliminar el objeto. La base de datos MUST rechazar cualquier intento de modificarlos.

#### Scenario: Modificar un evento

- **WHEN** algo intenta actualizar o borrar un evento de la cadena directamente en la base
- **THEN** la base rechaza la operación y el evento queda como estaba

#### Scenario: Objeto eliminado

- **WHEN** el dueño elimina un objeto que ya se prestó
- **THEN** los eventos de su cadena siguen guardados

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

### Requirement: La cadena del dueño

El dueño de un objeto SHALL poder ver su cadena de custodia como una lista de tramos, del más reciente al más viejo (RN-27, RN-29). Cada tramo MUST decir quién tuvo el objeto, desde cuándo, hasta cuándo y cuántos días. La cadena MUST incluir los tramos en que lo tuvo el dueño, empezando por la creación del objeto, y el tramo actual MUST no tener fin. Mientras el objeto está en traspaso, el tramo actual sigue siendo el de quien lo tiene (RN-21).

#### Scenario: Objeto que nunca se prestó

- **WHEN** el dueño pide la cadena de un objeto que nunca se prestó
- **THEN** recibe un solo tramo, suyo, desde la creación del objeto y sin fin

#### Scenario: Objeto pasado de mano en mano

- **WHEN** el dueño pide la cadena de un objeto que prestó a un miembro y que ese miembro pasó a un tercero
- **THEN** recibe tres tramos, del más reciente al más viejo: el del tercero sin fin, el del miembro y el suyo, cada uno con su comienzo, su fin y sus días

#### Scenario: Objeto devuelto

- **WHEN** el dueño pide la cadena de un objeto que le devolvieron
- **THEN** el tramo actual es suyo, desde la devolución, y debajo están el préstamo y su primer tramo

### Requirement: Contador de días

Los días de un tramo SHALL ser los días completos de 24 h entre su comienzo y su fin, o el momento actual del reloj de la app si es el tramo actual (RN-29). Un tramo de menos de 24 h MUST tener 0 días.

#### Scenario: Recién recibido

- **WHEN** el dueño mira la cadena 23 horas después de que un miembro recibió el objeto
- **THEN** el tramo actual tiene 0 días

#### Scenario: Muchos días

- **WHEN** el dueño mira la cadena 47 días y 5 horas después de que un miembro recibió el objeto
- **THEN** el tramo actual tiene 47 días

### Requirement: Historial en la página del objeto

La página del objeto SHALL mostrarle al dueño una sección "Historial" con la cadena de custodia, cada tramo con su persona, sus fechas y sus días, y el actual marcado como "lo tiene ahora". Los miembros del grupo MUST NOT ver esa sección.

#### Scenario: El dueño ve el historial

- **WHEN** el dueño abre la página de un objeto que se prestó
- **THEN** ve el historial con cada persona que lo tuvo, sus fechas y sus días

#### Scenario: Un miembro no ve el historial

- **WHEN** un miembro del grupo abre la página de un objeto de otro
- **THEN** no ve la sección "Historial", y sí quién lo tiene ahora
