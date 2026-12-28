# grupos Specification

## Purpose

Permite crear grupos de préstamo, listar los grupos de cada usuario, ver su detalle con los miembros y editar sus datos.

## Requirements

### Requirement: Crear un grupo

Un usuario con sesión SHALL poder crear todos los grupos que quiera, con un nombre de 3 a 50 caracteres y una descripción opcional de hasta 300. Los espacios al principio y al final MUST quitarse antes de validar, y una descripción vacía MUST guardarse como ausente. Quien crea el grupo MUST quedar como su administrador y como su primer miembro. Dos grupos MAY tener el mismo nombre.

#### Scenario: Grupo creado

- **WHEN** un usuario crea el grupo "Los del taller" con la descripción "Herramientas del barrio"
- **THEN** la respuesta es 201 con el grupo, y el usuario figura como su administrador y como su único miembro

#### Scenario: Sin descripción

- **WHEN** un usuario crea un grupo con la descripción "   "
- **THEN** el grupo se crea sin descripción

#### Scenario: Nombre inválido

- **WHEN** un usuario crea un grupo con un nombre de 2 caracteres, de más de 50 o formado solo por espacios
- **THEN** la respuesta es 422 y no se crea ningún grupo

#### Scenario: Descripción demasiado larga

- **WHEN** un usuario crea un grupo con una descripción de 301 caracteres
- **THEN** la respuesta es 422 y no se crea ningún grupo

#### Scenario: Nombre repetido

- **WHEN** dos usuarios crean cada uno un grupo llamado "Amigos"
- **THEN** se crean los dos grupos

### Requirement: Listar mis grupos

Un usuario SHALL poder listar los grupos de los que es miembro, ordenados por nombre. Cada grupo MUST indicar si el usuario es su administrador y cuántos miembros tiene. Los grupos de los que no es miembro MUST NOT aparecer.

#### Scenario: Administrador y miembro a la vez

- **WHEN** un usuario administra el grupo "Taller" y es miembro común de "Biblioteca"
- **THEN** el listado incluye los dos grupos, con "Taller" marcado como administrado y "Biblioteca" no

#### Scenario: Grupos ajenos

- **WHEN** un usuario lista sus grupos y existe otro grupo del que no es miembro
- **THEN** ese grupo no aparece

#### Scenario: Sin grupos

- **WHEN** un usuario que no es miembro de ningún grupo lista sus grupos
- **THEN** la respuesta es una lista vacía

### Requirement: Ver un grupo

Un miembro SHALL poder ver el detalle de su grupo: nombre, descripción, administrador y la lista de miembros con su nombre de usuario y la fecha en que entraron, con el administrador primero y los demás por orden de llegada.

#### Scenario: Detalle del grupo

- **WHEN** un miembro pide el detalle de su grupo
- **THEN** recibe el nombre, la descripción y los miembros, con el administrador primero

### Requirement: Editar un grupo

El administrador SHALL poder cambiar el nombre y la descripción de su grupo, con las mismas reglas que al crearlo.

#### Scenario: Nombre cambiado

- **WHEN** el administrador cambia el nombre de su grupo a "Taller del barrio"
- **THEN** la respuesta es 200 con el grupo actualizado, y sus miembros ven el nombre nuevo

#### Scenario: Datos inválidos al editar

- **WHEN** el administrador cambia el nombre a uno de 2 caracteres
- **THEN** la respuesta es 422 y el grupo no cambia

### Requirement: Páginas de grupos

El frontend SHALL mostrar en la página inicial los grupos del usuario, con su cantidad de miembros y una marca en los que administra, y un acceso para crear un grupo. MUST tener una página para crear un grupo, que al terminar lleva a la página del grupo nuevo, y una página por grupo con su nombre, su descripción y sus miembros. El administrador MUST poder editar el nombre y la descripción desde la página del grupo. Los errores de validación MUST mostrarse junto a cada campo.

#### Scenario: Sin grupos todavía

- **WHEN** un usuario sin grupos abre la página inicial
- **THEN** ve un mensaje que lo invita a crear su primer grupo y el acceso para crearlo

#### Scenario: Crear desde el frontend

- **WHEN** un usuario completa el formulario de grupo nuevo con datos válidos
- **THEN** se crea el grupo y se lo lleva a la página del grupo

#### Scenario: Nombre inválido en el formulario

- **WHEN** un usuario intenta crear un grupo con un nombre de 2 caracteres
- **THEN** ve el error junto al campo y no se envía el pedido

#### Scenario: Grupo inexistente o ajeno

- **WHEN** un usuario abre la página de un grupo del que no es miembro
- **THEN** ve un mensaje de que el grupo no existe, con un enlace a sus grupos
