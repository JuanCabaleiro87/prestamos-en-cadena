# membresias

## ADDED Requirements

### Requirement: Salida y pedido al mismo tiempo

Un pedido que llega mientras un miembro sale del grupo, o mientras lo quitan, MUST quedar ordenado con la salida: o el pedido prospera y la salida se rechaza (RN-08), o la salida prospera y el pedido no encuentra el objeto.

#### Scenario: Salida y pedido al mismo tiempo

- **WHEN** un miembro sale del grupo al mismo tiempo que otro pide uno de sus objetos disponibles
- **THEN** o el pedido recibe 201 y la salida 409, o la salida recibe 204 y el pedido 404, y nunca queda un objeto sin grupo en traspaso

## MODIFIED Requirements

### Requirement: Quitar a un miembro

El administrador SHALL poder quitar a un miembro de su grupo. MUST NOT poder quitarse a sí mismo, ni quitar a un miembro que tiene objetos en juego dentro de ese grupo (RN-08): objetos de otros en su poder, objetos propios que no están en sus manos, o un traspaso en curso en el que participa como quien pidió, quien tiene el objeto o su dueño. Al quitarlo, los objetos del miembro que estaban en ese grupo MUST quedar sin grupo (S-04).

#### Scenario: Miembro quitado

- **WHEN** el administrador quita a un miembro sin objetos en juego
- **THEN** la respuesta es 204 y el usuario ya no es miembro ni ve el grupo

#### Scenario: Los objetos del miembro quitado quedan sin grupo

- **WHEN** el administrador quita a un miembro que tenía objetos propios disponibles en el grupo
- **THEN** esos objetos quedan sin grupo, siguen siendo de su dueño y dejan de aparecer en el listado del grupo

#### Scenario: Quitarse a sí mismo

- **WHEN** el administrador intenta quitarse a sí mismo
- **THEN** la respuesta es 409 con un mensaje de que el administrador no puede dejar su grupo

#### Scenario: Miembro con objetos en juego

- **WHEN** el administrador intenta quitar a un miembro que tiene un objeto de otro, o que tiene prestado un objeto propio, en el grupo
- **THEN** la respuesta es 409 con un mensaje de que primero tiene que devolverse todo, y sigue siendo miembro

#### Scenario: Miembro con un traspaso en curso

- **WHEN** el administrador intenta quitar a un miembro que pidió un objeto del grupo, o cuyo objeto disponible fue pedido, y el pedido sigue en curso
- **THEN** la respuesta es 409, y sigue siendo miembro

#### Scenario: Usuario que no es miembro

- **WHEN** el administrador intenta quitar a alguien que no es miembro del grupo
- **THEN** la respuesta es 404

### Requirement: Salir de un grupo

Un miembro SHALL poder salir de un grupo cuando quiera, con la misma restricción de RN-08: no puede tener objetos de otros en su poder, objetos propios que no están en sus manos, ni participar de un traspaso en curso del grupo. El administrador MUST NOT poder salir de su propio grupo (RN-08a). Al salir, los objetos del miembro que estaban en ese grupo MUST quedar sin grupo (S-04).

#### Scenario: Salida

- **WHEN** un miembro sin objetos en juego sale del grupo
- **THEN** la respuesta es 204 y deja de ver el grupo

#### Scenario: Sus objetos quedan sin grupo

- **WHEN** un miembro con objetos propios disponibles en el grupo sale de él
- **THEN** esos objetos quedan sin grupo y dejan de aparecer en el listado del grupo, y los de sus otros grupos quedan como estaban

#### Scenario: El administrador intenta salir

- **WHEN** el administrador intenta salir de su grupo
- **THEN** la respuesta es 409 con un mensaje de que el administrador no puede dejar su grupo

#### Scenario: Salir con objetos en juego

- **WHEN** un miembro que tiene un objeto de otro, o que tiene prestado un objeto propio, en el grupo intenta salir
- **THEN** la respuesta es 409 con un mensaje de que primero tiene que devolver todo, y sigue siendo miembro

#### Scenario: Salir con un traspaso en curso

- **WHEN** un miembro que pidió un objeto del grupo, con el pedido en curso, intenta salir
- **THEN** la respuesta es 409, y sigue siendo miembro hasta que el pedido se cancele o se complete
