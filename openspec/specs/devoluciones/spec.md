# devoluciones Specification

## Purpose

Cómo vuelve un objeto a su dueño: quien lo tiene lo devuelve directamente al dueño, que confirma que lo recibió, y el dueño puede reclamarlo en cualquier momento, lo que cancela el pedido en curso y deja el objeto marcado hasta que vuelve (RN-15, RN-24 a RN-26, S-16).

## Requirements

### Requirement: Devolver un objeto

Quien tiene un objeto ajeno SHALL poder devolverlo directamente a su dueño en cualquier momento, sin importar por cuántas manos pasó (RN-25). La devolución MUST crear un traspaso de tipo devolución, ya aprobado y dirigido al dueño, y el objeto MUST pasar a "en traspaso", todavía a nombre de quien lo tenía (RN-21). Si el objeto tenía un pedido en curso, la devolución MUST cancelarlo. La devolución la inicia solo quien tiene el objeto.

#### Scenario: Devolución de un objeto prestado

- **WHEN** quien tiene un objeto prestado lo devuelve
- **THEN** la respuesta es 201 con una devolución aprobada dirigida al dueño, y el objeto queda en traspaso, todavía a nombre de quien lo tenía

#### Scenario: Devolución después de varias manos

- **WHEN** el tercer miembro que tiene un objeto lo devuelve
- **THEN** la devolución va al dueño, no a quien se lo pasó

#### Scenario: Devolver con un pedido en curso

- **WHEN** quien tiene un objeto lo devuelve mientras otro miembro se lo había pedido
- **THEN** el pedido queda cancelado y arranca la devolución

#### Scenario: Devolución ya en curso

- **WHEN** quien tiene un objeto intenta devolverlo con una devolución en curso
- **THEN** la respuesta es 409 con un mensaje de que ya está volviendo a su dueño

#### Scenario: El dueño intenta devolver lo que tiene

- **WHEN** el dueño intenta devolver un objeto que tiene él
- **THEN** la respuesta es 409 con un mensaje de que ya lo tiene

### Requirement: Confirmar la devolución

El dueño SHALL confirmar que recibió el objeto devuelto (RN-26). Recién entonces el objeto MUST volver a estar disponible, a nombre de su dueño, y sin la marca de reclamado. La devolución MAY cancelarse, por el dueño o por quien tiene el objeto, mientras no se confirmó (RN-23a): el objeto vuelve a estar prestado, con quien lo tenía, y reclamado si lo estaba.

#### Scenario: Devolución confirmada

- **WHEN** el dueño confirma que recibió un objeto devuelto
- **THEN** la devolución queda completada y el objeto queda disponible, en manos del dueño

#### Scenario: Devolución de un objeto reclamado

- **WHEN** el dueño confirma que recibió un objeto reclamado
- **THEN** el objeto queda disponible y deja de estar reclamado

#### Scenario: Devolución cancelada

- **WHEN** quien tiene el objeto cancela la devolución antes de que el dueño la confirme
- **THEN** el objeto vuelve a estar prestado, con quien lo tenía, y la cadena de custodia no cambia

#### Scenario: Objeto devuelto que se elimina

- **WHEN** el dueño elimina un objeto que le devolvieron
- **THEN** la respuesta es 204 y la cadena de custodia del objeto queda guardada

### Requirement: Reclamar un objeto

El dueño SHALL poder reclamar su objeto cuando lo tiene otro miembro, lo tenga quien lo tenga (RN-24). El objeto MUST quedar marcado como reclamado y quedarse con quien lo tenía, y el reclamo MUST cancelar cualquier pedido en curso del objeto (RN-24a). Un objeto reclamado solo se puede devolver. MUST NOT poder reclamarse un objeto que el dueño tiene, uno ya reclamado ni uno con una devolución en curso (S-16).

#### Scenario: Reclamo de un objeto prestado

- **WHEN** el dueño reclama un objeto prestado
- **THEN** el objeto queda reclamado y sigue prestado, con quien lo tenía

#### Scenario: Reclamo con un pedido en curso

- **WHEN** el dueño reclama un objeto que otro miembro pidió a quien lo tiene
- **THEN** el pedido queda cancelado, y el objeto queda reclamado y prestado, con quien lo tenía

#### Scenario: Reclamo con una devolución en curso

- **WHEN** el dueño intenta reclamar un objeto que le están devolviendo
- **THEN** la respuesta es 409 con un mensaje de que el objeto ya está volviendo, y la devolución no cambia

#### Scenario: Reclamar lo que ya tiene

- **WHEN** el dueño intenta reclamar un objeto que tiene él
- **THEN** la respuesta es 409 con un mensaje de que ya lo tiene

#### Scenario: Reclamar dos veces

- **WHEN** el dueño intenta reclamar un objeto que ya está reclamado
- **THEN** la respuesta es 409 con un mensaje de que ya lo reclamó

#### Scenario: Reclamo y confirmación al mismo tiempo

- **WHEN** el dueño reclama un objeto al mismo tiempo que quien lo pidió confirma la entrega
- **THEN** las dos acciones se ordenan de a una y el objeto queda en un estado válido: o el reclamo canceló el pedido, o el objeto cambió de mano y queda reclamado en manos de quien lo recibió

### Requirement: Devolver y reclamar desde el frontend

La página del objeto SHALL mostrar el botón "Devolver" a quien tiene un objeto ajeno que se puede devolver, y "Reclamar" al dueño cuando puede reclamarlo. Antes de reclamar, MUST mostrar un aviso de confirmación: se cancela cualquier traspaso en curso y el objeto queda reclamado hasta que el dueño confirme que lo recibió. El reclamo se hace solo si el dueño confirma (RN-24b).

#### Scenario: Devolver desde el frontend

- **WHEN** quien tiene un objeto ajeno lo devuelve desde la página del objeto
- **THEN** el objeto se muestra en traspaso y la devolución aparece en su página de pedidos

#### Scenario: Aviso antes de reclamar

- **WHEN** el dueño toca "Reclamar" en la página de su objeto prestado
- **THEN** ve el aviso de lo que va a pasar, y si cancela, el objeto no se reclama

#### Scenario: Reclamo confirmado

- **WHEN** el dueño confirma el reclamo
- **THEN** el objeto se muestra reclamado y desaparece el botón "Reclamar"

### Requirement: Reclamados y devoluciones a la vista

Los objetos reclamados SHALL mostrarse marcados en los listados y en su página. Las devoluciones en curso MUST aparecer en "Pedidos", con la confirmación para el dueño y la cancelación para los dos, y contar en el enlace del encabezado cuando esperan la confirmación del usuario.

#### Scenario: Marca de reclamado

- **WHEN** un miembro abre la página de un grupo con un objeto reclamado
- **THEN** ve el objeto marcado como reclamado, junto a quién lo tiene

#### Scenario: Confirmar la devolución desde "Pedidos"

- **WHEN** el dueño confirma en "Pedidos" que recibió un objeto devuelto
- **THEN** la devolución desaparece de la lista y el objeto se muestra disponible
