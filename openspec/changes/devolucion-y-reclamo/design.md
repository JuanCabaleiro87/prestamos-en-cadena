# Design

## Context

El cambio 4 dejó armado el traspaso: `Transfer` con su máquina de estados (pendiente → aprobado → completado, o rechazado o cancelado), las transiciones del objeto como métodos de `Item`, la cadena de custodia de la que se deduce quién tiene el objeto, y el orden de locks del ADR 0006 (primero el objeto, después el pedido). Hoy `Item.hand_over(to)` siempre deja el objeto prestado, así que un objeto que salió de manos de su dueño nunca vuelve a estar disponible. Un índice único parcial asegura como mucho un traspaso en curso por objeto.

## Goals / Non-Goals

**Goals:**

- Devolver y reclamar con las reglas en el dominio, probadas sin base (lo pide el brief para RN-24 a RN-26).
- Reutilizar el traspaso del cambio 4 para la devolución, sin duplicar la confirmación, la cancelación ni los locks.
- Que la API diga qué puede hacer cada usuario con cada objeto, como ya lo hace con los pedidos.
- Ordenar reclamo, devolución y confirmación simultáneos con el mismo lock del objeto.

**Non-Goals:**

- Las notificaciones de reclamo, devolución y cancelación (cambio 7).
- Retirar un reclamo: el objeto queda reclamado hasta que vuelve al dueño.
- Que el dueño registre una devolución sin que la inicie quien tiene el objeto (decisión de RN-25).
- La vista de la cadena de custodia y el contador de días (cambio 6).

## Decisions

### 1. La devolución es un `Transfer` de tipo `RETURN`

`TransferKind` tiene dos valores, `REQUEST` y `RETURN`, guardados en `transfers.kind`. Una devolución nace **aprobada** (no necesita aprobaciones: el que lo tiene la inicia y el dueño la recibe), con `requester_id` = el dueño, `holder_id` = quien lo tiene y `needs_owner_approval` falso. Así `confirm`, `cancel`, `actions_for` y `participants` funcionan sin cambios: confirma quien recibe (el dueño) y cancelan los dos.

`requester_id` pasa a significar "quien recibe el objeto", que en un pedido es quien lo pidió y en una devolución es el dueño. Se documenta en el dominio en vez de renombrar la columna y el campo de la API, que tocaría todo el cambio 4. Un `CHECK` en la base asegura que una devolución vaya siempre al dueño y sin aprobación del dueño.

*Alternativa descartada:* una tabla `returns` con su propia máquina de estados, que duplica confirmar, cancelar, los locks, el índice de un traspaso por objeto y la página de pedidos.

### 2. El reclamo es una marca del objeto, no un estado

RN-14 tiene tres estados y RN-15 dice que reclamado es **además** del estado. Se guarda como `items.reclaimed_at` (fecha, para el contador del cambio 6 si hace falta) y el dominio lo expone como `Item.reclaimed`. Se quita solo cuando el objeto vuelve al dueño: `hand_over(to)` deja el objeto disponible y sin reclamo si `to` es el dueño, y prestado si no. Cancelar o rechazar un traspaso (`end_transfer`) no toca la marca.

### 3. Las reglas viven en funciones puras del dominio

- `reclaim(item, user_id, active, now)` devuelve el objeto reclamado y, si había, el pedido cancelado. Verifica en orden: que sea el dueño (403), que no lo tenga él (409, "Ese objeto ya lo tenés vos"), que no esté reclamado (409) y que no haya una devolución en curso (409, S-16).
- `return_item(item, user_id, active, *, transfer_id, now)` devuelve el objeto en traspaso, el pedido cancelado si había, y la devolución. Verifica que sea quien lo tiene (403), que no sea el dueño (409, mismo mensaje) y que no haya otra devolución en curso (409).
- `ensure_requestable` suma el reclamo (RN-18) después de los chequeos de S-09.

`active` es el traspaso en curso del objeto, que el caso de uso lee ya bloqueado. Cancelarlo reutiliza `Transfer.cancel` con quien reclama o devuelve como `closed_by`.

### 4. Acciones del objeto calculadas en el dominio

`Item.actions_for(user_id)` devuelve `ItemAction.REQUEST`, `RETURN` y `RECLAIM` según las mismas reglas, y la API las expone como `actions` en `ItemResponse`. El frontend deja de calcular `canRequest` y dibuja los botones a partir de `actions`, igual que en "Pedidos".

Para eso el objeto necesita saber si tiene una devolución en curso: `Item.returning` es un dato derivado, como `holder_id`. El repositorio lo calcula con un `EXISTS` sobre los traspasos en curso de tipo devolución (cubierto por el índice único parcial de `item_id`), y `update` lo ignora.

### 5. Locks: primero el objeto, después su traspaso en curso

Reclamar y devolver siguen el ADR 0006: `items.get_for_update(item_id)` y después `transfers.get_active_for_item_for_update(item_id)`, un método nuevo del puerto. Con eso:

- Reclamo y confirmación simultáneos se ordenan: si gana el reclamo, el pedido queda cancelado y la confirmación recibe 409; si gana la confirmación, el objeto cambia de mano y el reclamo lo marca en manos de quien lo recibió.
- Reclamo y devolución simultáneos: si gana la devolución, el reclamo recibe 409 (S-16); si gana el reclamo, la devolución sigue (un objeto reclamado se puede devolver).
- Dos devoluciones simultáneas: una recibe 201 y la otra 409, con el índice único como respaldo.

El ADR 0006 suma estos dos casos de uso al orden de locks.

### 6. Endpoints

- `POST /api/items/{id}/return` con `item: VisibleItem` (404 para quien no ve el objeto); el 403 para quien lo ve pero no lo tiene lo da el dominio. Responde 201 con la devolución (`TransferResponse`, que suma `kind`).
- `POST /api/items/{id}/reclaim` con `item: OwnedItem` (403 para los demás miembros). Responde 200 con el objeto (`ItemResponse`, que suma `reclaimed` y `actions`).

Son acciones con nombre propio, como las del pedido, y no un `PATCH` del estado.

### 7. Migración

Agrega `items.reclaimed_at` (nulo) y `transfers.kind` (`server_default 'request'`, así los traspasos existentes quedan como pedidos), un `CHECK` de valores de `kind` y otro de que una devolución vaya al dueño sin aprobación del dueño. RN-08 no cambia: un objeto reclamado y prestado ya cuenta, y una devolución en curso es un traspaso en curso.

### 8. Frontend

- Página del objeto: "Devolver" y "Reclamar" según `actions`, los dos con `ConfirmDialog`. El de reclamar tiene el texto de RN-24b; el de devolver avisa que se cancela un pedido en curso si lo hay.
- Marca "Reclamado" en "Mis objetos", la sección del grupo y la página del objeto.
- En "Pedidos", las devoluciones tienen sus propios textos ("Te está devolviendo…", "Se lo estás devolviendo a…") con las mismas acciones; el contador del encabezado ya cuenta `confirm`.

## Risks / Trade-offs

- **`requester_id` con dos significados** → se documenta en el dominio y en el `TransferResponse`, el `CHECK` de la base lo hace explícito, y el frontend elige los textos por `kind`.
- **Un dato derivado más por objeto (`returning`)** → es un `EXISTS` sobre un índice; los listados siguen siendo una sola consulta.
- **El reclamo no se puede deshacer** → es lo que dice el brief; si en uso resulta incómodo, retirar el reclamo es un cambio chico en el dominio.
