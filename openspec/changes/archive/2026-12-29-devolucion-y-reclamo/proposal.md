# Proposal

## Why

Con el cambio 4 los objetos ya pasan de mano en mano, pero una vez prestados no hay forma de que vuelvan a su dueño: no se pueden devolver ni reclamar, y por eso tampoco se pueden eliminar ni cambiar de grupo. Este cambio cierra el ciclo del préstamo. Cubre RN-15 y RN-24 a RN-26, con S-16 confirmado y las dos decisiones nuevas de RN-25 (la devolución cancela un pedido en curso y la inicia siempre quien tiene el objeto).

## What Changes

- **Devolver** (RN-25, RN-26): quien tiene un objeto ajeno lo devuelve directamente a su dueño, sin importar por cuántas manos pasó. El objeto queda en traspaso, todavía a nombre de quien lo tenía, hasta que el dueño confirma que lo recibió (RN-22). Recién entonces vuelve a "disponible", se quita la marca de reclamado y se registra el cambio en la cadena de custodia. Si el objeto tenía un pedido en curso, la devolución lo cancela.
- **Reclamar** (RN-15, RN-24, RN-24a): el dueño reclama su objeto lo tenga quien lo tenga. El objeto queda marcado como "reclamado", se cancela cualquier pedido en curso y se queda con quien lo tenía. Un objeto reclamado no se puede pedir (RN-18): solo se puede devolver. No se puede reclamar un objeto que está volviendo al dueño (S-16), ni uno que el dueño ya tiene.
- **Aviso antes de reclamar** (RN-24b): el frontend pide una confirmación que explica que se cancela cualquier traspaso en curso y que el objeto queda reclamado hasta que el dueño confirme que lo recibió.
- **La devolución es un traspaso más:** un pedido de tipo "devolución" que nace aprobado, lo confirma el dueño y lo pueden cancelar los dos (RN-23a). Cancelarla deja el objeto prestado, con quien lo tenía, y reclamado si lo estaba. Aparece en la página "Pedidos" con las mismas acciones.
- **Acciones del objeto:** la API dice qué puede hacer el usuario con cada objeto (pedirlo, devolverlo o reclamarlo), como ya lo hace con los pedidos, y el frontend dibuja los botones a partir de eso.
- **Frontend:** botones "Devolver" y "Reclamar" (con su confirmación) en la página del objeto, la marca "Reclamado" en los listados y las tarjetas de devolución en "Pedidos".

## Capabilities

### New Capabilities

- `devoluciones`: devolver un objeto a su dueño, reclamarlo, la marca de reclamado y sus pantallas.

### Modified Capabilities

- `pedidos`: un objeto reclamado no se puede pedir; los traspasos pasan a tener un tipo (pedido o devolución), con las acciones de cada uno.
- `objetos`: el detalle y los listados muestran si el objeto está reclamado y qué acciones tiene el usuario; un objeto devuelto vuelve a poder eliminarse y cambiarse de grupo.
- `cadena-de-custodia`: la devolución confirmada también agrega un evento, y deja el objeto en manos del dueño.
- `control-de-acceso`: reclamar está reservado al dueño, y devolver a quien tiene el objeto.

## Impact

- **Backend:** el dominio del reclamo y de la devolución (en `Item` y en `domain/transfers.py`), sus casos de uso, `TransferKind`, el pedido en curso de un objeto bloqueado en el repositorio, y los endpoints `POST /api/items/{id}/return` y `POST /api/items/{id}/reclaim`.
- **Base de datos:** migración con `items.reclaimed_at` y `transfers.kind` (los pedidos existentes quedan como "pedido"), con un `CHECK` de que una devolución va siempre al dueño.
- **Frontend:** la página del objeto, los listados, las tarjetas de "Pedidos" y el cliente de la API regenerado.
- **Docs:** `brief.md` ya tiene las decisiones; se actualizan `CLAUDE.md` y el ADR 0006 (orden de locks del reclamo y de la devolución).
