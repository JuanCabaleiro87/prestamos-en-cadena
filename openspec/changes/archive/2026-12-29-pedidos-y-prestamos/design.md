# Design

## Context

Ver proposal.md (Why). El backend ya tiene usuarios, grupos, membresías, invitaciones y objetos, con arquitectura hexagonal: dominio puro, puertos como `Protocol`, casos de uso `async` que reciben los puertos por nombre, y los adaptadores elegidos en `adapters/http/dependencies.py` (ADR 0004). La autorización por recurso responde 404 a quien no puede ver el recurso y 403 a quien lo ve pero no puede hacer la acción (ADR 0005).

Lo que este cambio encuentra hecho:

- `ItemState` (disponible, prestado, en traspaso) ya está en el dominio y en la base, y `ensure_with_owner` aplica RN-11. Todo objeto nace disponible y nada cambia su estado todavía.
- RN-08 usa el puerto `ItemsInPlay`, que implementa `NoItemsYet` (siempre "no hay nada en juego"). Los casos de uso de salir y quitar ya llaman al puerto y dejan los objetos del miembro sin grupo.
- Eliminar un objeto borra la fila.
- Las invitaciones ya resolvieron una carrera con `SELECT ... FOR UPDATE` y un índice único parcial: el mismo patrón sirve acá.

Decisiones confirmadas con Juan antes de la spec: S-09 (no se pide lo propio ni lo que uno ya tiene), la cadena de custodia nace en este cambio, eliminar pasa a ser un borrado lógico, y RN-08 cuenta también los traspasos en curso.

## Goals / Non-Goals

**Goals:**

- Dos máquinas de estados explícitas en el dominio, la del pedido y la del objeto, probadas sin base.
- Que las carreras sobre un objeto (dos pedidos, cancelar y confirmar, pedir y eliminar, pedir y salir del grupo) las ordene Postgres, con un único punto de serialización por objeto.
- Que quién tiene el objeto salga de la cadena de custodia y no de una columna que se pueda desincronizar.

**Non-Goals:**

- Devolución y reclamo (cambio 5). Por eso un objeto prestado no vuelve a "disponible" en este cambio: solo pasa a otro miembro.
- La vista de la cadena completa para el dueño y el contador de días (cambio 6).
- Notificaciones (cambio 7). El pedido guarda quién lo cerró y cuándo, para que ese cambio tenga de dónde sacarlo.
- Varios pedidos pendientes por objeto (RN-19a queda a revisar con el uso).

## Decisions

### 1. El pedido es una entidad con su propia máquina de estados

`domain/transfers.py` define `Transfer` (dataclass inmutable) y `TransferStatus`:

```
PENDING ──(todas las aprobaciones)──▶ APPROVED ──confirm()──▶ COMPLETED
   ├──reject()──▶ REJECTED
   └──cancel()──▶ CANCELLED ◀──cancel()── APPROVED
```

El pedido guarda `item_id`, `requester_id` (quien lo pidió y lo va a recibir), `holder_id` (quien tenía el objeto al pedirlo), `owner_id`, `needs_owner_approval`, `holder_approved_at`, `owner_approved_at`, `created_at`, `closed_at` y `closed_by`. `owner_id` se copia del objeto aunque se pueda deducir: no cambia nunca y simplifica las consultas de autorización y de RN-08.

- `needs_owner_approval = item.requires_approval and holder_id != owner_id`, calculado al pedir (RN-20). Si el dueño cambia `consultar` después, el pedido en curso no cambia: las reglas no se mueven a mitad del juego.
- `approve(user_id, now)` registra la aprobación de quien tiene el objeto o del dueño. Si el dueño tiene el objeto, su aprobación como tenedor alcanza (RN-20). Cuando están todas las necesarias, el pedido pasa a `APPROVED`, sin importar el orden (RN-20a).
- `reject(user_id, now)` solo lo puede hacer alguien cuya aprobación falta. Quien ya aprobó y se arrepiente cancela.
- `cancel(user_id, now)` en `PENDING` o `APPROVED`, por cualquiera de los tres (RN-23a).
- `confirm(user_id, now)` solo en `APPROVED` y solo por quien lo pidió (RN-22).
- `actions_for(user_id)` devuelve las acciones que ese usuario puede hacer ahora. La API la expone, y el frontend dibuja los botones con eso, sin repetir las reglas.

Los errores separan "no te corresponde" (`NotTransferParticipantActionError`, 403) de "no es el momento" (`TransferNotPendingError`, `TransferNotApprovedError`, `TransferClosedError` y `TransferAlreadyAnsweredError`, todos 409). Cada método valida primero quién, después cuándo, así un 403 no depende del estado.

Nombre: en inglés el pedido es `Transfer`, porque cubre todo el traspaso, desde que se pide hasta que se confirma. En la interfaz y en los textos sigue siendo "pedido".

### 2. Las transiciones del objeto, también en el dominio

`domain/items.py` suma las transiciones del objeto, cada una como método de `Item`:

```
AVAILABLE ──start_transfer()──▶ IN_TRANSFER ──hand_over(to)──▶ LENT
LENT      ──start_transfer()──▶ IN_TRANSFER
IN_TRANSFER ──end_transfer()──▶ AVAILABLE (si lo tiene el dueño) o LENT (si no)
```

- `ensure_requestable(item, requester_id)` aplica RN-18 y S-09: lanza `OwnItemRequestError` si es suyo, `AlreadyHoldingItemError` si ya lo tiene y `ItemAlreadyRequestedError` si está en traspaso. El orden importa: a quien pide su propio objeto en traspaso le sirve más saber que es suyo.
- `end_transfer()` no necesita recordar el estado anterior: alcanza con saber quién tiene el objeto, que no cambió durante el traspaso (RN-21).
- `hand_over(to)` cambia quién lo tiene y lo deja `LENT`. Que vuelva al dueño (y quede `AVAILABLE`) es del cambio 5.

`Item` gana `holder_id`. En la base no es una columna: lo calcula el repositorio a partir de la cadena (decisión 3).

### 3. Cadena de custodia: eventos inmutables, y quién lo tiene se deduce de ella

Tabla `custody_events` (`id`, `item_id`, `transfer_id`, `from_user_id`, `to_user_id`, `occurred_at`), con índice por `(item_id, occurred_at)`. El puerto `CustodyRepository` solo tiene `add`: no hay forma de editar ni borrar desde el código.

Además, la migración crea un **trigger** `BEFORE UPDATE OR DELETE` que lanza una excepción. Así RN-28 la garantiza la base, también frente a un `UPDATE` escrito a mano. `TRUNCATE` no dispara triggers de fila, así que los tests de integración siguen vaciando la tabla.

Quién tiene el objeto es una subconsulta correlacionada en el repositorio de objetos: el `to_user_id` del último evento (por `occurred_at` y después por `id`, que es UUID v7), o `owner_id` si no hay eventos. `ItemView` suma `holder_username`.

Alternativa descartada: una columna `holder_id` en `items`, actualizada en cada confirmación. Es más rápida de leer, pero duplica un dato que el brief define como deducido del historial (RN-28), y podría desincronizarse. Con pocos eventos por objeto, la subconsulta con índice es barata. Si algún día pesa, la columna se agrega como caché, sin cambiar el dominio.

### 4. Un solo punto de serialización: la fila del objeto

Toda operación que cambia un objeto o su pedido toma primero `SELECT ... FOR UPDATE` sobre la fila del objeto, y recién después lee y modifica el pedido. Es el único lock que hace falta para ordenar:

- **Dos pedidos a la vez** (RN-19a): el segundo espera el lock, lee el objeto ya en traspaso y recibe 409.
- **Cancelar y confirmar a la vez** (RN-23a, RN-22): el segundo espera, relee el pedido ya cerrado y recibe 409.
- **Pedir y eliminar o mover** (RN-11): eliminar y mover releen el objeto con el lock antes de aplicar `ensure_with_owner`. Si ganó el pedido, el objeto está en traspaso y reciben 409; si ganó la eliminación, el pedido no encuentra el objeto (404).

Por eso el endpoint de pedir no usa la dependencia `VisibleItem` (que lee sin lock): el caso de uso bloquea el objeto y verifica la visibilidad sobre la versión bloqueada.

Siempre se bloquea en el mismo orden (objeto, después pedido), así dos operaciones no pueden esperarse en círculo (deadlock). Como respaldo, un **índice único parcial** en `transfers(item_id) WHERE status IN ('pending', 'approved')` hace imposible un segundo pedido activo aunque algún camino futuro se olvide del lock. Es el mismo patrón de las invitaciones.

### 5. Salir del grupo y pedir a la vez: lock sobre la membresía

El lock del objeto no alcanza para RN-08: salir del grupo no toca ningún objeto ajeno, y un pedido nuevo podría colarse entre la verificación de RN-08 y el borrado de la membresía (*check-then-act*). Se resuelve así:

- Salir y quitar bloquean primero la membresía (`FOR UPDATE`) y después los objetos propios del miembro en ese grupo (`FOR UPDATE`). Recién entonces consultan RN-08.
- Pedir bloquea el objeto y después la membresía de quien pide (`FOR SHARE`).

Si gana el pedido, la salida ve el traspaso y recibe 409. Si gana la salida, el pedido encuentra el objeto sin grupo, o a quien pide fuera del grupo, y recibe 404. No hay ciclo de esperas: la salida bloquea la membresía de quien sale y sus propios objetos; el pedido, un objeto ajeno y la membresía de quien pide.

Estos locks quedan dentro de los repositorios (`get_for_update`, `lock_owned_in_group`, `get_membership_for_update` y `get_membership_for_share`), y los casos de uso solo deciden el orden. Va al ADR 0006 ("Concurrencia con bloqueos de fila en Postgres"), junto con la decisión 4.

### 6. RN-08 con datos reales

`SqlAlchemyItemsInPlay` reemplaza a `NoItemsYet` con una sola consulta `EXISTS` sobre los objetos no eliminados del grupo. Hay objetos en juego si se cumple cualquiera de estas condiciones:

- el miembro tiene un objeto ajeno (es quien lo tiene y no es el dueño),
- tiene un objeto propio que no está disponible (prestado o en traspaso),
- o pidió un objeto del grupo y el pedido sigue en curso.

Quien tiene el objeto o es su dueño en un traspaso en curso ya cae en las dos primeras condiciones. El puerto y los casos de uso no cambian, como estaba previsto en el cambio 2. Se borra `adapters/persistence/items_in_play.py`.

### 7. Borrado lógico

`items` suma `deleted_at` (nullable). Eliminar lo completa con el reloj de la app. Todas las consultas del repositorio filtran `deleted_at IS NULL`, incluidos `get` y `get_for_update`, así un objeto eliminado es indistinguible de uno inexistente (404), igual que en la API de hoy. El dominio no se entera: `Item` no tiene `deleted_at`, y el puerto mantiene `delete(item_id)`, ahora con `now`.

### 8. Casos de uso y puertos

`application/transfers.py`, con `TransferPorts(items, transfers, custody, groups, clock)`:

- `request_item(item_id, requester, *, ports)`: bloquea el objeto, verifica que lo vea (si no, 404) y que quien pide siga en el grupo (`FOR SHARE`), aplica `ensure_requestable`, crea el pedido y deja el objeto en traspaso.
- `approve_transfer`, `reject_transfer`, `cancel_transfer` y `confirm_transfer(transfer, user, *, ports)`: reciben el pedido ya autorizado (decisión 9), bloquean el objeto, releen el pedido y aplican la transición. Rechazar y cancelar llaman a `item.end_transfer()`. Confirmar agrega el evento de custodia y llama a `item.hand_over(requester)`.
- `list_my_transfers(user, *, transfers)`: los pedidos en curso del usuario, del más nuevo al más viejo, con los nombres para mostrar (`TransferView`).

`MembershipPorts` no cambia. Los casos de uso de salir y quitar suman los dos locks de la decisión 5, a través de `groups.get_membership_for_update` y `items.lock_owned_in_group`.

### 9. API y autorización por pedido

- `POST /api/items/{item_id}/transfers` → 201 con el pedido.
- `GET /api/transfers` → los pedidos en curso del usuario.
- `GET /api/transfers/{transfer_id}` y `POST /api/transfers/{transfer_id}/{approve|reject|cancel|confirm}` → 200 con el pedido actualizado.

Cada acción tiene su propio endpoint, no un `PATCH` con el estado nuevo: así cada una documenta sus errores en el OpenAPI y el cliente generado tiene una función por acción.

La dependencia `InvolvedTransfer` lee `transfer_id` de la ruta y responde 404 si el usuario no es quien pidió, quien tenía el objeto ni el dueño, incluido el administrador del grupo (ADR 0005). Las reglas de "quién hace qué" (403) viven en el dominio (decisión 1), no en la dependencia.

`TransferResponse` incluye el objeto (`id` y `name`), las tres personas (`id` y `username`), el estado, `needs_owner_approval`, `holder_approved`, `owner_approved`, `created_at` y `actions` (la lista de `actions_for` del usuario que pregunta). `ItemResponse` suma `holder` (`id` y `username`).

### 10. Frontend

- `lib/transfers/`: claves de query (`['transfers']`), `useMyTransfers` y las mutaciones. Después de cada acción se invalidan `['transfers']` y las claves del objeto (`['items']`, `['items', id]` y `['groups', id, 'items']`), así los listados muestran el estado nuevo sin recargar.
- Página `/pedidos`: una tarjeta por pedido, con el objeto, las personas, qué aprobaciones faltan y un botón por cada acción de `actions`. Rechazar y cancelar piden confirmación con `confirm-dialog`.
- Encabezado: enlace "Pedidos" con la cantidad de pedidos cuyas acciones incluyen aprobar, rechazar o confirmar. Se refresca al volver a la pestaña (`refetchOnWindowFocus`), sin polling: las notificaciones del cambio 7 deciden eso.
- Página del objeto: botón "Pedir prestado" si el usuario no es el dueño, no lo tiene y el objeto no está en traspaso. El backend igual lo valida, y un 409 muestra su mensaje.
- Los listados muestran "Lo tiene <usuario>" cuando quien lo tiene no es el dueño.

## Risks / Trade-offs

- **[Locks con esperas]** Un request que espera un lock ocupa una conexión del pool. → Las transacciones son cortas (un request) y no hay llamadas externas dentro de ellas. El pool por defecto alcanza para el MVP.
- **[La subconsulta del tenedor en cada listado]** → Con el índice `(item_id, occurred_at)` y pocos eventos por objeto es barata. Si pesa, se agrega una columna como caché (decisión 3).
- **[Pedidos que nunca se cierran]** Un pedido aprobado que nadie confirma deja el objeto en traspaso para siempre. → Cualquiera de los tres lo puede cancelar (RN-23a). Los plazos están fuera del MVP.
- **[Tests de concurrencia no deterministas]** → Como en las invitaciones, los tests lanzan las dos operaciones con `asyncio.gather` y verifican el resultado en los dos órdenes posibles, sin depender de cuál gana.
- **[El trigger complica los fixtures]** → `TRUNCATE` no dispara triggers de fila. Un test verifica que un `UPDATE` directo falla.

## Migration Plan

Una migración nueva: crea `transfers` (con el `CHECK` de estados y el índice único parcial), `custody_events` (con su índice y el trigger) y la columna `items.deleted_at`. El `downgrade` borra el trigger, la función, las tablas y la columna. Se prueba con `alembic upgrade head`, `downgrade -1` y `upgrade head` contra la base de desarrollo, y la CI corre las migraciones contra la base de tests.

## Open Questions

Ninguna: las decisiones pendientes se confirmaron antes de la spec.
