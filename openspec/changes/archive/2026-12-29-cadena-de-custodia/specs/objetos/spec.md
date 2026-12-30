## MODIFIED Requirements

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
