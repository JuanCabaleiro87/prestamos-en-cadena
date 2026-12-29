# membresias Specification

## Purpose

Define cómo entra y sale la gente de un grupo: la búsqueda de usuarios para invitar, el ciclo de las invitaciones, quitar miembros y salir, con las restricciones de RN-08 y RN-08a.

## Requirements

### Requirement: Buscar usuarios para invitar

El administrador de un grupo SHALL poder buscar usuarios para invitar escribiendo al menos 2 caracteres. La búsqueda MUST devolver hasta 10 usuarios, ordenados por nombre, cuyo nombre de usuario contiene el texto sin distinguir mayúsculas. Los caracteres del texto MUST tomarse literalmente (un `_` no es un comodín). MUST NOT aparecer el propio administrador, los miembros del grupo ni quienes tienen una invitación pendiente a ese grupo. La respuesta MUST incluir solo el id y el nombre de usuario.

#### Scenario: Coincidencia parcial

- **WHEN** el administrador busca "ATI" y existen los usuarios "mati", "matias_r" y "lucia"
- **THEN** recibe "mati" y "matias_r"

#### Scenario: Texto demasiado corto

- **WHEN** el administrador busca "m"
- **THEN** la respuesta es 422

#### Scenario: Guion bajo literal

- **WHEN** el administrador busca "a_b" y existen los usuarios "a_b" y "axb"
- **THEN** recibe solo "a_b"

#### Scenario: Excluidos de la búsqueda

- **WHEN** el administrador busca un texto que coincide con él mismo, con un miembro, con alguien con invitación pendiente y con un usuario sin relación con el grupo
- **THEN** recibe solo al usuario sin relación con el grupo

#### Scenario: Como mucho 10

- **WHEN** el administrador busca un texto que coincide con 15 usuarios
- **THEN** recibe los primeros 10 por orden de nombre

### Requirement: Invitar a un usuario

El administrador SHALL poder invitar a un usuario a su grupo por su nombre de usuario. Un usuario MUST tener como mucho una invitación pendiente por grupo, incluso si llegan dos invitaciones al mismo tiempo. MUST NOT poder invitarse a quien ya es miembro, y si el usuario no existe la respuesta MUST ser 404. Las invitaciones no vencen.

#### Scenario: Invitación enviada

- **WHEN** el administrador invita a "mati", que no es miembro
- **THEN** la respuesta es 201 con la invitación pendiente, y "mati" la ve entre sus invitaciones

#### Scenario: Ya es miembro

- **WHEN** el administrador invita a un miembro del grupo
- **THEN** la respuesta es 409 con un mensaje de que ya es miembro

#### Scenario: Ya tiene una invitación pendiente

- **WHEN** el administrador invita a alguien que ya tiene una invitación pendiente a ese grupo
- **THEN** la respuesta es 409 con un mensaje de que ya está invitado

#### Scenario: Dos invitaciones al mismo tiempo

- **WHEN** llegan a la vez dos pedidos para invitar al mismo usuario al mismo grupo
- **THEN** uno responde 201 y el otro 409, y queda una sola invitación pendiente

#### Scenario: Usuario inexistente

- **WHEN** el administrador invita a un nombre de usuario que no existe
- **THEN** la respuesta es 404

#### Scenario: Volver a invitar

- **WHEN** el administrador invita a alguien que rechazó una invitación anterior, o que salió del grupo o fue quitado
- **THEN** se crea una invitación pendiente nueva

### Requirement: Invitaciones pendientes del grupo

El administrador SHALL poder ver las invitaciones pendientes de su grupo, con el usuario invitado y la fecha, y cancelar cualquiera de ellas mientras siga pendiente.

#### Scenario: Cancelar una invitación

- **WHEN** el administrador cancela una invitación pendiente
- **THEN** la respuesta es 204, la invitación deja de estar pendiente y el invitado ya no la ve

#### Scenario: Invitación ya respondida

- **WHEN** el administrador cancela una invitación que el invitado ya aceptó o rechazó
- **THEN** la respuesta es 409 y la invitación no cambia

### Requirement: Responder una invitación

El invitado SHALL poder ver sus invitaciones pendientes, con el nombre del grupo y quién lo invitó, y aceptarlas o rechazarlas. Al aceptar MUST pasar a ser miembro del grupo. Solo una invitación pendiente MUST poder responderse, y solo por el invitado: para cualquier otro usuario la invitación no existe (404). Si el invitado responde al mismo tiempo que el administrador cancela, MUST quedar solo uno de los dos resultados.

#### Scenario: Aceptar

- **WHEN** el invitado acepta una invitación pendiente
- **THEN** la respuesta es 200, pasa a ser miembro del grupo y el grupo aparece en su listado

#### Scenario: Rechazar

- **WHEN** el invitado rechaza una invitación pendiente
- **THEN** la respuesta es 204, no pasa a ser miembro y la invitación deja de estar pendiente

#### Scenario: Invitación ya respondida o cancelada

- **WHEN** el invitado acepta una invitación que ya rechazó o que el administrador canceló
- **THEN** la respuesta es 409 y no pasa a ser miembro

#### Scenario: Invitación ajena

- **WHEN** un usuario intenta aceptar una invitación dirigida a otro
- **THEN** la respuesta es 404

#### Scenario: Aceptar y cancelar a la vez

- **WHEN** el invitado acepta al mismo tiempo que el administrador cancela la misma invitación
- **THEN** uno de los dos pedidos tiene éxito y el otro responde 409, y la membresía existe solo si ganó la aceptación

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

### Requirement: Páginas de membresías

En la página del grupo, el administrador SHALL poder buscar usuarios e invitarlos, ver y cancelar las invitaciones pendientes y quitar miembros, y un miembro común SHALL poder salir del grupo. Quitar a alguien y salir MUST pedir una confirmación antes de hacerse. El frontend MUST tener una página de invitaciones recibidas, con aceptar y rechazar, y un enlace a ella en el encabezado. Los errores del backend (por ejemplo, la restricción de RN-08) MUST mostrarse con el mensaje que envía.

#### Scenario: Invitar desde la página del grupo

- **WHEN** el administrador escribe parte de un nombre, elige un usuario de los resultados y lo invita
- **THEN** el usuario aparece entre las invitaciones pendientes del grupo y deja de aparecer en la búsqueda

#### Scenario: Miembro común

- **WHEN** un miembro común abre la página del grupo
- **THEN** ve los miembros y el botón para salir, pero no la búsqueda, las invitaciones pendientes ni los botones para quitar

#### Scenario: Confirmar la salida

- **WHEN** un miembro pide salir del grupo y confirma
- **THEN** sale del grupo y se lo lleva a la página inicial

#### Scenario: Aceptar desde la página de invitaciones

- **WHEN** un usuario acepta una invitación desde la página de invitaciones
- **THEN** la invitación desaparece de la lista y el grupo aparece en la página inicial

#### Scenario: Sin invitaciones

- **WHEN** un usuario sin invitaciones pendientes abre la página de invitaciones
- **THEN** ve un mensaje de que no tiene invitaciones

### Requirement: Salida y pedido al mismo tiempo

Un pedido que llega mientras un miembro sale del grupo, o mientras lo quitan, MUST quedar ordenado con la salida: o el pedido prospera y la salida se rechaza (RN-08), o la salida prospera y el pedido no encuentra el objeto.

#### Scenario: Salida y pedido al mismo tiempo

- **WHEN** un miembro sale del grupo al mismo tiempo que otro pide uno de sus objetos disponibles
- **THEN** o el pedido recibe 201 y la salida 409, o la salida recibe 204 y el pedido 404, y nunca queda un objeto sin grupo en traspaso
