# Proposal

## Why

Los grupos ya existen (cambio 2), pero todavía no tienen nada para prestar. Este cambio agrega los objetos: cada usuario carga los suyos, decide en qué grupo está cada uno y los miembros de ese grupo los ven. Es la base de los pedidos y préstamos del cambio 4. Cubre RN-09 a RN-13 y RN-16, con los supuestos S-02 a S-05 ya confirmados.

## What Changes

- ABM de objetos para su dueño (RN-09): nombre (2 a 60 caracteres), descripción opcional (hasta 300, S-05), categoría obligatoria, imagen opcional (una URL http o https de hasta 500 caracteres) y `consultar` (RN-12), que es verdadero por defecto (S-02). Solo el dueño puede editarlo o eliminarlo.
- Categorías fijas cargadas por una migración (S-03): Libros, Juegos de mesa, Videojuegos, Películas y series, Música, Herramientas, Electrónica, Cocina, Deportes, Camping y viajes, Ropa y disfraces, y Otra.
- Grupo del objeto (RN-10): un objeto está en un solo grupo o en ninguno (S-04). El dueño lo pone en un grupo del que es miembro, lo cambia o lo quita. Sin grupo, solo lo ve su dueño.
- Estado del objeto (RN-14) desde ahora: el objeto guarda su estado, que en este cambio siempre es "disponible". La regla de RN-11 (eliminar, cambiar de grupo o quitar del grupo solo si lo tiene el dueño) vive en el dominio con sus tests. El cambio 4 agrega las transiciones y quién tiene el objeto.
- Listado de los objetos de un grupo para sus miembros (RN-16), con su categoría, su dueño y su estado. Quién lo tiene llega en el cambio 4, junto con los préstamos.
- **Cambia una regla del cambio 2:** cuando el dueño sale de un grupo o lo quitan, sus objetos de ese grupo quedan sin grupo (S-04). RN-08 ya garantiza que en ese momento no hay ninguno prestado.
- Autorización por objeto: el dueño ve y administra el suyo; un miembro del grupo del objeto lo ve pero no lo puede tocar (403); para cualquier otro, el objeto no existe (404). El administrador del grupo no gestiona objetos ajenos (RN-05).
- Frontend: páginas "Mis objetos", "Nuevo objeto" y la del objeto (editar, cambiar de grupo y eliminar), la sección de objetos en la página de cada grupo y un enlace "Mis objetos" en el encabezado.

## Capabilities

### New Capabilities

- `objetos`: categorías, ABM de objetos, grupo del objeto, la regla de RN-11, el listado de los objetos de un grupo y las páginas correspondientes del frontend.

### Modified Capabilities

- `membresias`: al salir de un grupo o ser quitado, los objetos del usuario en ese grupo quedan sin grupo.
- `control-de-acceso`: se agrega la autorización por objeto (quién lo ve y quién lo puede modificar).

## Impact

- **Backend:** dominio del objeto (con su estado y la regla de RN-11) y de las categorías, sus casos de uso, puertos y adaptadores, las dependencias de autorización por objeto y los endpoints de `/api/categories`, `/api/items` y `/api/groups/{id}/items`. Los casos de uso de salir y quitar miembros suman un paso.
- **Base de datos:** migración con las tablas `categories` (con el seed) e `items`.
- **Frontend:** páginas `/objetos`, `/objetos/nuevo` y `/objetos/[id]`, la sección de objetos en `/grupos/[id]`, el enlace del encabezado y el cliente de la API regenerado.
- **Docs:** `brief.md` ya tiene los supuestos confirmados; `CLAUDE.md` se actualiza.
