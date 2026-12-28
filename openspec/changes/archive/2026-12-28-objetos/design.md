# Design

## Context

Ver proposal.md (Why). El backend ya tiene usuarios, grupos, membresías e invitaciones, con arquitectura hexagonal: dominio puro, puertos como `Protocol`, casos de uso `async` que reciben los puertos por nombre, y los adaptadores elegidos en `adapters/http/dependencies.py` (ADR 0004). La autorización por recurso se resuelve con dependencias que leen el id de la ruta y responden 404 a quien no puede ver el recurso y 403 a quien lo ve pero no lo puede modificar (ADR 0005).

Restricciones que condicionan el diseño:

- Los préstamos llegan en el cambio 4. En este cambio todo objeto está en poder de su dueño, pero RN-11 se tiene que poder probar desde ahora (decisión: el estado se guarda desde este cambio).
- RN-08 (no salir de un grupo con objetos en juego) usa el puerto `ItemsInPlay`, que por ahora implementa `NoItemsYet`. No cambia en este cambio.
- Los tests de integración vacían todas las tablas del `metadata` después de cada test con `TRUNCATE`, lo que borraría el seed de categorías.

## Goals / Non-Goals

**Goals:**

- Que el estado del objeto y la regla de RN-11 queden en el dominio, listos para que el cambio 4 sume las transiciones sin tocar los casos de uso de este cambio.
- Que salir de un grupo o ser quitado deje los objetos propios sin grupo en la misma transacción.

**Non-Goals:**

- Quién tiene el objeto, la cadena de custodia y las transiciones de estado (cambios 4 y 6). La marca de reclamado (RN-15) llega en el cambio 5.
- Bloqueos de filas sobre el objeto: en este cambio no hay operaciones que compitan por él. Llegan con los pedidos del cambio 4.
- Subir imágenes o mostrarlas a través de un proxy propio.

## Decisions

### 1. El estado del objeto existe desde ahora, con los tres valores de RN-14

`domain/items.py` define `ItemState` (StrEnum) con `AVAILABLE`, `LENT` e `IN_TRANSFER`, y `Item` (dataclass inmutable) con `owner_id`, `group_id` (opcional), `state` y los datos del objeto. La regla de RN-11 es una función del dominio, `ensure_with_owner(item)`, que lanza `ItemNotWithOwnerError` si el estado no es `AVAILABLE`. Los casos de uso de eliminar y de cambiar o quitar el grupo la llaman antes de escribir.

En este cambio ningún caso de uso crea un objeto en otro estado, pero el enum ya tiene los tres valores: así la regla se prueba en el dominio, en los casos de uso (con un objeto `LENT` armado en el test) y en la API (con un objeto guardado directamente en la base con otro estado). El cambio 4 suma las transiciones (la máquina de estados) sobre este mismo enum.

- *Alternativa:* un puerto provisorio que responde "lo tiene el dueño", como `ItemsInPlay` en el cambio 2. Descartada por decisión del usuario: el estado es parte del objeto y tener la columna desde ahora evita una migración de datos en el cambio 4.
- *Alternativa:* un enum con un solo valor (`AVAILABLE`). Descartada: no permitiría probar RN-11 hasta el cambio 4.

### 2. Categorías: tabla con un seed en la migración, identificadas por slug

La tabla `categories` tiene `slug` (clave primaria, por ejemplo `herramientas`), `name` (para mostrar) y `position` (el orden del listado). La misma migración que crea la tabla la carga con `op.bulk_insert`, y `items.category` es una clave foránea al slug. La API usa el slug como identificador de la categoría, tanto al crear un objeto como al devolverlo (junto con su nombre).

El dominio conoce `Category(slug, name)`, pero no el listado: el caso de uso valida que la categoría exista a través del puerto `CategoryRepository` y lanza `UnknownCategoryError` (422) si no.

En los tests de integración, el `TRUNCATE` posterior a cada test excluye las tablas de seed (un conjunto `SEED_TABLES` en `tests/integration/conftest.py`), así las categorías siguen cargadas como las deja la migración.

- *Alternativa:* un enum de Python sin tabla. Descartada: el brief pide una tabla con seed, y con la tabla el listado se cambia con una migración sin tocar el código.
- *Alternativa:* ids numéricos. Descartada: el slug es estable, legible en la API y en los tests, y no depende del orden de inserción.
- *Alternativa:* un seed aparte (un script o un comando). Descartada: la migración garantiza que toda base, incluida la de tests y la de CI, tenga las categorías sin un paso extra.

### 3. Endpoints: los datos por `PATCH` y el grupo por un endpoint propio

| Método y ruta | Quién | Qué hace |
|---|---|---|
| `GET /api/categories` | cualquier usuario con sesión | el listado, en orden |
| `POST /api/items` | cualquier usuario con sesión | crea un objeto propio (opcionalmente en un grupo) |
| `GET /api/items` | cualquier usuario con sesión | sus objetos, por nombre, con el nombre del grupo |
| `GET /api/items/{item_id}` | dueño o miembro del grupo del objeto | el detalle |
| `PATCH /api/items/{item_id}` | dueño | edita nombre, descripción, categoría, imagen y `consultar` |
| `PUT /api/items/{item_id}/group` | dueño | `{"group_id": "..."}` lo pone en un grupo o lo cambia; `{"group_id": null}` lo quita |
| `DELETE /api/items/{item_id}` | dueño | lo elimina (204) |
| `GET /api/groups/{group_id}/items` | miembro del grupo | los objetos del grupo, por nombre, con su dueño |

El grupo tiene su propio endpoint porque sigue reglas distintas de los datos: RN-11 se aplica solo a dónde está el objeto, mientras que los datos se pueden editar en cualquier estado. Además, en un `PATCH` habría que distinguir "no lo mandé" de "lo mando en `null`" para quitarlo del grupo. En el `PATCH`, igual que al editar un grupo, un campo ausente queda como estaba y una descripción o imagen `""` se borra.

En la API, `consultar` se llama `requires_approval` (identificadores en inglés). En la interfaz se muestra como "Pedir mi aprobación antes de prestarlo".

- *Alternativa:* `group_id` dentro del `PATCH`, usando `model_fields_set` de Pydantic para distinguir ausente de `null`. Descartada por lo de arriba: mezcla dos reglas en un endpoint y hace más difícil leer el contrato.

### 4. Autorización por objeto con dependencias, como en los grupos

Hay dos dependencias nuevas en `adapters/http/dependencies.py`, que leen `item_id` de la ruta:

- `VisibleItem` llama al caso de uso `get_visible_item(item_id, user)`. Devuelve el objeto si el usuario es su dueño o es miembro del grupo en el que está. Si no, lanza `ItemNotFoundError` (404), igual que si el objeto no existiera.
- `OwnedItem` llama a `get_owned_item(item_id, user)`. Primero aplica la misma visibilidad (404 para quien no lo ve), y después lanza `NotItemOwnerError` (403) si quien lo ve no es el dueño. Ese es el caso del administrador del grupo (RN-05).

Es la misma regla de ADR 0005, aplicada a otro recurso: a quien ya sabe que el objeto existe se le dice que no puede (403), y a los demás no se les revela (404). No hace falta un ADR nuevo.

Poner un objeto en un grupo verifica que el dueño sea miembro del grupo de destino con el puerto de grupos. Si no lo es, se responde `GroupNotFoundError` (404), el mismo error que ya devuelven las rutas de grupo a quien no es miembro.

### 5. Salir o ser quitado deja los objetos sin grupo, en la misma transacción

El puerto `ItemRepository` suma `remove_from_group(group_id, owner_id)`, que pasa a `group_id = NULL` los objetos de ese dueño en ese grupo. `MembershipPorts` suma `items`, y el paso compartido de salir y quitar (`_remove_if_nothing_in_play`) lo llama después de verificar RN-08 y junto con borrar la membresía. Como hay una transacción por request, o pasan las dos cosas o ninguna.

Ese paso no verifica RN-11 objeto por objeto: RN-08 ya garantiza que ningún objeto propio está prestado en ese grupo. El cambio 4 tiene que revisar esto cuando defina si un objeto "en traspaso" cuenta como en juego para RN-08.

- *Alternativa:* bloquear la salida mientras el miembro tenga objetos en el grupo. Descartada por decisión del usuario: el administrador no podría quitar a alguien sin su ayuda.

### 6. Eliminar es un borrado real, por ahora

`DELETE` borra la fila. Hoy ningún otro dato apunta a un objeto. Cuando el cambio 4 agregue la cadena de custodia (inmutable, RN-28), va a tener que decidir qué pasa con el historial de un objeto eliminado (por ejemplo, pasar a un borrado lógico). Queda anotado en el issue del cambio 4.

### 7. Validación de la imagen en el dominio, con la stdlib

`normalize_image_url` quita espacios, convierte `""` en `None` y valida con `urllib.parse.urlsplit` que el esquema sea `http` o `https`, que haya un host y que no pase de 500 caracteres. Vive en el dominio porque es una regla del objeto (S-05) y la stdlib alcanza. Si no es válida, lanza `InvalidImageUrlError` (422). El modelo de Pydantic de la API reutiliza las constantes de largo, como en usuarios y grupos.

### 8. Frontend

- **Páginas:** `/objetos` (Mis objetos), `/objetos/nuevo` y `/objetos/[id]`. Esta última sigue el patrón de `/grupos/[id]`: una página estática que lee `params` dentro de un `<Suspense>`. El encabezado suma "Mis objetos", y la página del grupo, una sección "Objetos del grupo".
- **Datos:** claves de TanStack Query `['items']` (mis objetos), `['items', id]`, `['groups', id, 'items']` (bajo el prefijo del grupo, así invalidar el grupo también refresca su listado) y `['categories']`, con `staleTime: Infinity` porque las categorías no cambian.
- **Formulario:** React Hook Form + zod con las mismas reglas que el backend. La categoría se elige en un `<select>` nativo, accesible y fácil de probar, con el estilo de los inputs de shadcn. `consultar` es un checkbox marcado por defecto. El grupo se elige en la página del objeto, con un `<select>` de los grupos del usuario más "Sin grupo".
- **Imágenes:** `<img>` común, con `loading="lazy"` y `referrerPolicy="no-referrer"`, no `next/image`. Las URLs son de cualquier dominio y `next/image` exige declarar cada dominio en `remotePatterns`. La regla `@next/next/no-img-element` se desactiva en esa línea con la justificación. Si la imagen no carga, se muestra un recuadro con la inicial del objeto.
- **Confirmación de eliminar:** `ConfirmDialog`, con humor ("El objeto desaparece de la app, no de tu casa").

## Risks / Trade-offs

- [Las imágenes de URLs externas le muestran al sitio que las aloja la IP de quien mira el grupo] → `referrerPolicy="no-referrer"` evita que también sepa desde qué página; un proxy de imágenes queda fuera del MVP, igual que la subida de imágenes.
- [El borrado real de objetos choca con la cadena de custodia inmutable del cambio 4] → Hoy no hay historial; queda anotado en el issue del cambio 4 para decidirlo ahí.
- [Dejar los objetos sin grupo al salir supone que RN-08 cubre todos los objetos que no están con su dueño] → Hoy todo objeto está disponible; el cambio 4 tiene que incluir los objetos en traspaso en `ItemsInPlay` o en este paso. Queda anotado en el issue.
- [Excluir el seed del `TRUNCATE` permite que un test que modifique categorías contamine a los demás] → Ningún caso de uso escribe categorías; un test de la migración verifica que el listado sea el esperado.

## Migration Plan

Una migración nueva crea `categories` (con el seed) e `items`, con la clave foránea a `users`, `groups` y `categories`, un índice por `owner_id` y otro por `group_id`, y un `CHECK` con los tres estados. El `downgrade` borra las dos tablas. No hay datos previos que migrar.
