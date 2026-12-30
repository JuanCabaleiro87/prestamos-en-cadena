# objetos Specification

## Purpose

Permite que cada usuario cargue sus objetos, con su categoría y la opción de pedir su aprobación antes de prestarlos, y que decida en qué grupo está cada uno, para que los miembros de ese grupo lo vean.

## Requirements

### Requirement: Categorías

El sistema SHALL ofrecer un listado fijo de categorías, en este orden: Libros, Juegos de mesa, Videojuegos, Películas y series, Música, Herramientas, Electrónica, Cocina, Deportes, Camping y viajes, Ropa y disfraces, y Otra. Cada categoría MUST tener un identificador estable y un nombre para mostrar. Los usuarios MUST NOT poder crear, editar ni borrar categorías.

#### Scenario: Listado de categorías

- **WHEN** un usuario con sesión pide las categorías
- **THEN** recibe las 12 categorías en ese orden, con "Otra" al final

### Requirement: Datos de un objeto

Un objeto SHALL tener un nombre de 2 a 60 caracteres, una descripción opcional de hasta 300 (S-05), una categoría del listado, una imagen opcional y `consultar` (RN-12). La imagen MUST ser una URL http o https de hasta 500 caracteres. Los espacios al principio y al final del nombre, la descripción y la imagen MUST quitarse antes de validar, y una descripción o imagen vacía MUST guardarse como ausente.

#### Scenario: Datos inválidos

- **WHEN** un usuario crea un objeto con un nombre de 1 carácter o de más de 60, una descripción de 301 caracteres, una categoría que no existe o una imagen que no es una URL http o https
- **THEN** la respuesta es 422 y no se crea ningún objeto

#### Scenario: Sin descripción ni imagen

- **WHEN** un usuario crea un objeto con la descripción "   " y la imagen ""
- **THEN** el objeto se crea sin descripción y sin imagen

### Requirement: Crear un objeto

Un usuario con sesión SHALL poder crear objetos propios. `consultar` MUST ser verdadero si no se indica (S-02). El objeto MUST nacer disponible, con quien lo crea como dueño, y MAY crearse directamente en un grupo del que el usuario es miembro; si no se indica un grupo, queda sin grupo.

#### Scenario: Objeto creado

- **WHEN** un usuario crea el objeto "Taladro percutor" en la categoría Herramientas, sin indicar `consultar` ni grupo
- **THEN** la respuesta es 201 con el objeto disponible, con `consultar` verdadero, sin grupo y con el usuario como dueño

#### Scenario: Creado en un grupo

- **WHEN** un miembro de un grupo crea un objeto indicando ese grupo
- **THEN** el objeto se crea en ese grupo

#### Scenario: Grupo ajeno

- **WHEN** un usuario crea un objeto indicando un grupo del que no es miembro
- **THEN** la respuesta es 404 y no se crea ningún objeto

### Requirement: Mis objetos

Un usuario con sesión SHALL poder listar sus objetos, ordenados por nombre, cada uno con su categoría, su estado, si está reclamado, quién lo tiene y el grupo en el que está, si está en alguno, y, si lo tiene otra persona, cuántos días lleva con él (RN-29). Los objetos de otros usuarios y los eliminados MUST NOT aparecer.

#### Scenario: Listado propio

- **WHEN** un usuario con un objeto en un grupo y otro sin grupo pide sus objetos
- **THEN** recibe los dos, ordenados por nombre, con el nombre del grupo del primero y sin grupo el segundo

#### Scenario: Objeto prestado

- **WHEN** un usuario con un objeto prestado pide sus objetos
- **THEN** ese objeto aparece prestado, con el nombre de usuario de quien lo tiene

#### Scenario: Sin objetos

- **WHEN** un usuario sin objetos pide sus objetos
- **THEN** recibe una lista vacía

#### Scenario: Días con quien lo tiene

- **WHEN** un usuario con un objeto que un miembro recibió hace 12 días pide sus objetos
- **THEN** ese objeto dice que lo tiene ese miembro hace 12 días, y los que están en sus manos no tienen contador

### Requirement: Ver un objeto

El dueño de un objeto y los miembros del grupo en el que está SHALL poder ver su detalle: nombre, descripción, categoría, imagen, `consultar`, estado, si está reclamado, dueño, quién lo tiene, grupo, las acciones que el usuario puede hacer con él (pedirlo, devolverlo o reclamarlo) y, solo para el dueño, cuántos días lleva con él quien lo tiene (RN-29, RN-29a). Un objeto eliminado MUST responder 404, igual que uno inexistente.

#### Scenario: El dueño ve su objeto

- **WHEN** el dueño pide el detalle de su objeto sin grupo
- **THEN** recibe el detalle completo, y quien lo tiene es él

#### Scenario: Un miembro del grupo ve el objeto

- **WHEN** un miembro del grupo de un objeto pide su detalle
- **THEN** recibe el detalle, con el nombre de usuario del dueño y de quien lo tiene

#### Scenario: Objeto eliminado

- **WHEN** alguien pide el detalle de un objeto eliminado
- **THEN** la respuesta es 404

#### Scenario: Acciones del objeto

- **WHEN** quien tiene un objeto ajeno pide su detalle
- **THEN** entre las acciones está devolverlo, y no pedirlo ni reclamarlo

#### Scenario: Contador para el dueño

- **WHEN** el dueño pide el detalle de su objeto prestado
- **THEN** el detalle incluye cuántos días lleva con él quien lo tiene

#### Scenario: Sin contador para los demás

- **WHEN** un miembro del grupo pide el detalle de un objeto prestado de otro
- **THEN** ve quién lo tiene, pero no hace cuántos días (RN-29a)

### Requirement: Editar un objeto

El dueño SHALL poder editar el nombre, la descripción, la categoría, la imagen y `consultar` de su objeto, con las reglas de los datos de un objeto. Los campos que no se envían MUST quedar como estaban. Editar estos datos MUST estar permitido en cualquier estado del objeto.

#### Scenario: Edición

- **WHEN** el dueño cambia el nombre de su objeto y desactiva `consultar`
- **THEN** la respuesta es 200 con el objeto actualizado, y los demás datos quedan como estaban

#### Scenario: Quitar la descripción

- **WHEN** el dueño edita su objeto con la descripción ""
- **THEN** el objeto queda sin descripción

#### Scenario: Datos inválidos al editar

- **WHEN** el dueño edita su objeto con un nombre de 1 carácter
- **THEN** la respuesta es 422 y el objeto queda como estaba

### Requirement: Grupo del objeto

El dueño SHALL poder poner su objeto en un grupo del que es miembro, cambiarlo de grupo o quitarlo del grupo (RN-10). Un objeto MUST estar en un solo grupo a la vez o en ninguno. Cambiar de grupo o quitarlo del grupo MUST estar permitido solo cuando el objeto está disponible, es decir, en poder de su dueño (RN-11). Sin grupo, el objeto MUST verlo solo su dueño (S-04).

#### Scenario: Poner en un grupo

- **WHEN** el dueño pone su objeto sin grupo en un grupo del que es miembro
- **THEN** la respuesta es 200 y los miembros de ese grupo lo ven en el listado del grupo

#### Scenario: Cambiar de grupo

- **WHEN** el dueño pasa su objeto disponible de un grupo a otro del que también es miembro
- **THEN** el objeto aparece en el listado del grupo nuevo y deja de aparecer en el del anterior

#### Scenario: Quitar del grupo

- **WHEN** el dueño quita su objeto disponible del grupo
- **THEN** el objeto queda sin grupo y los miembros de ese grupo dejan de verlo

#### Scenario: Grupo ajeno

- **WHEN** el dueño intenta poner su objeto en un grupo del que no es miembro
- **THEN** la respuesta es 404 y el objeto queda donde estaba

#### Scenario: Objeto que no tiene el dueño

- **WHEN** el dueño intenta cambiar de grupo o quitar del grupo un objeto que no está disponible
- **THEN** la respuesta es 409 con un mensaje de que primero tiene que volver a sus manos, y el objeto queda donde estaba

### Requirement: Eliminar un objeto

El dueño SHALL poder eliminar su objeto solo cuando está disponible (RN-11). La eliminación MUST ser lógica: el objeto deja de aparecer en todos los listados y no se puede ver, editar ni pedir, pero su cadena de custodia queda guardada (RN-28).

#### Scenario: Eliminación

- **WHEN** el dueño elimina su objeto disponible
- **THEN** la respuesta es 204 y el objeto ya no aparece en sus objetos ni en el listado de su grupo

#### Scenario: Eliminar un objeto que ya se prestó

- **WHEN** el dueño elimina un objeto disponible que le devolvieron
- **THEN** la respuesta es 204, y los eventos de su cadena de custodia siguen guardados

#### Scenario: Eliminar un objeto que no tiene el dueño

- **WHEN** el dueño intenta eliminar un objeto que no está disponible
- **THEN** la respuesta es 409 con un mensaje de que primero tiene que volver a sus manos, y el objeto no se elimina

### Requirement: Objetos del grupo

Un miembro SHALL poder ver el listado de los objetos del grupo, de todos sus miembros (incluidos los suyos), ordenados por nombre, cada uno con su categoría, su imagen, su dueño, su estado, si está reclamado, quién lo tiene ahora y `consultar` (RN-16). Los objetos eliminados MUST NOT aparecer.

#### Scenario: Listado del grupo

- **WHEN** un miembro pide los objetos de un grupo con objetos de dos miembros
- **THEN** recibe todos, ordenados por nombre, cada uno con el nombre de usuario de su dueño, su estado y quién lo tiene

#### Scenario: Objeto prestado en el listado

- **WHEN** un miembro pide los objetos de un grupo con un objeto prestado
- **THEN** ese objeto aparece prestado, con quien lo tiene ahora, que no es su dueño

#### Scenario: Objetos sin grupo u otro grupo

- **WHEN** un miembro pide los objetos de un grupo
- **THEN** no aparecen los objetos sin grupo ni los de otros grupos, aunque sean de miembros de este

### Requirement: Páginas de mis objetos

El frontend SHALL tener una página "Mis objetos", con los objetos del usuario y un acceso para crear uno, y una página para crear un objeto, que al terminar lleva a la página del objeto. El encabezado MUST tener un enlace a "Mis objetos". Los errores de validación MUST mostrarse junto a cada campo.

#### Scenario: Sin objetos todavía

- **WHEN** un usuario sin objetos abre "Mis objetos"
- **THEN** ve un mensaje que lo invita a cargar su primer objeto y el acceso para crearlo

#### Scenario: Crear desde el frontend

- **WHEN** un usuario completa el formulario de objeto nuevo con datos válidos
- **THEN** se crea el objeto, con `consultar` marcado si no lo cambió, y se lo lleva a la página del objeto

#### Scenario: Imagen inválida en el formulario

- **WHEN** un usuario escribe una imagen que no es una URL http o https
- **THEN** ve el error junto al campo y no se envía el pedido

#### Scenario: Contador con humor

- **WHEN** un usuario abre "Mis objetos" con un taladro que mati tiene hace 47 días
- **THEN** la tarjeta del taladro dice "mati lleva 47 días con tu Taladro"

### Requirement: Página del objeto

El frontend SHALL tener una página por objeto con su detalle. El dueño MUST poder editar sus datos, elegir su grupo entre los suyos (o ninguno) y eliminarlo con una confirmación. Un miembro del grupo del objeto MUST ver el detalle sin esas acciones.

#### Scenario: Eliminar desde el frontend

- **WHEN** el dueño elimina su objeto y confirma
- **THEN** se elimina y se lo lleva a "Mis objetos"

#### Scenario: Cambiar de grupo desde el frontend

- **WHEN** el dueño elige otro de sus grupos para su objeto
- **THEN** el objeto pasa a ese grupo y la página muestra el grupo nuevo

#### Scenario: Un miembro ve el objeto

- **WHEN** un miembro del grupo abre la página de un objeto de otro
- **THEN** ve el detalle y el dueño, sin los controles para editar, cambiar de grupo ni eliminar

#### Scenario: Objeto inexistente o ajeno

- **WHEN** un usuario abre la página de un objeto que no puede ver
- **THEN** ve un mensaje de que el objeto no existe, con un enlace a sus objetos

### Requirement: Objetos en la página del grupo

La página de cada grupo SHALL mostrar los objetos del grupo, cada uno con un enlace a su página.

#### Scenario: Objetos en la página del grupo

- **WHEN** un miembro abre la página de un grupo con objetos
- **THEN** ve cada objeto con su imagen (si tiene), su categoría, su dueño y su estado

#### Scenario: Quién lo tiene en la página del grupo

- **WHEN** un miembro abre la página de un grupo con un objeto prestado
- **THEN** ve, junto al objeto, quién lo tiene ahora

#### Scenario: Grupo sin objetos

- **WHEN** un miembro abre la página de un grupo sin objetos
- **THEN** ve un mensaje de que todavía nadie cargó objetos en el grupo

### Requirement: Mover o eliminar frente a un pedido simultáneo

Cambiar de grupo, quitar del grupo o eliminar un objeto MUST quedar ordenado con un pedido que llega al mismo tiempo: o el pedido prospera y la otra acción recibe 409 (RN-11), o la otra acción prospera y el pedido no encuentra el objeto.

#### Scenario: Eliminar y pedir al mismo tiempo

- **WHEN** el dueño elimina su objeto disponible al mismo tiempo que un miembro lo pide
- **THEN** o la eliminación recibe 204 y el pedido 404, o el pedido recibe 201 y la eliminación 409, y nunca queda un pedido sobre un objeto eliminado
