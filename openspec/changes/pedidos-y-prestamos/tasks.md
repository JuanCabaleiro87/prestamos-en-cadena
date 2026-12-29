# Tasks

## 1. Dominio (sin base)

- [x] 1.1 TDD: tests de `ensure_requestable` (objeto propio con `OwnItemRequestError`, objeto que ya tiene con `AlreadyHoldingItemError`, en traspaso con `ItemAlreadyRequestedError`, disponible y prestado pasan) en rojo; `holder_id` en `Item`, los errores y la regla en verde.
- [x] 1.2 TDD: tests de las transiciones del objeto (`start_transfer` desde disponible y prestado, y error desde en traspaso; `end_transfer` vuelve a disponible o a prestado según quién lo tiene; `hand_over` cambia quién lo tiene y lo deja prestado) en rojo, y los métodos de `Item` en verde.
- [x] 1.3 TDD: tests de la creación del pedido (`needs_owner_approval` según `consultar` y según quién lo tiene) y de `approve` (el dueño que lo tiene lo aprueba solo; las dos aprobaciones en cualquier orden; aprobar dos veces con `TransferAlreadyAnsweredError`; quien pidió con `NotTransferParticipantActionError`; el dueño sin aprobación pendiente con 403) en rojo, y `domain/transfers.py` en verde.
- [x] 1.4 TDD: tests de `reject`, `cancel` y `confirm` (quién puede, en qué estado, `closed_by` y `closed_at`, el 403 antes que el 409) en rojo, y las transiciones en verde.
- [x] 1.5 TDD: tests de `actions_for` para cada participante en cada estado en rojo, y la función en verde.

## 2. Puertos y casos de uso

- [x] 2.1 Crear los puertos `TransferRepository` (`add`, `update`, `get`, `get_for_update`, `list_active_for`) y `CustodyRepository` (`add`), sumar `get_for_update` y `lock_owned_in_group` a `ItemRepository`, `get_membership_for_update` y el `for_share` de `get_membership` a `GroupRepository`, y `delete(item_id, now)`. Actualizar los fakes de `tests/fakes.py` (el tenedor sale de los eventos en memoria; los eliminados no aparecen). Verificar con pyright que cada fake cumple su puerto y que `tests/architecture` sigue en verde.
- [x] 2.2 TDD: tests de `request_item` (pedido pendiente y objeto en traspaso; pedido en cadena dirigido a quien lo tiene; 404 para quien no ve el objeto o ya no es miembro; los tres errores de `ensure_requestable`) en rojo, y `application/transfers.py` con `TransferPorts` en verde.
- [x] 2.3 TDD: tests de `approve_transfer` y `reject_transfer` (el objeto vuelve a su estado anterior al rechazar) en rojo, y los casos de uso en verde.
- [x] 2.4 TDD: tests de `confirm_transfer` (evento de custodia de quien lo tenía a quien lo pidió con la hora del reloj, objeto prestado a nombre de quien lo recibió) y de `cancel_transfer` (en pendiente y en aprobado, el objeto vuelve a como estaba, sin evento) en rojo, y los casos de uso en verde.
- [x] 2.5 TDD: tests de `list_my_transfers` (los tres roles, solo en curso, del más nuevo al más viejo) y de `get_involved_transfer` (404 para quien no participa, también el administrador del grupo) en rojo, y los casos de uso en verde.
- [x] 2.6 TDD: tests de `delete_item` con borrado lógico (no aparece en los listados y `get` no lo encuentra) y de que `delete_item` y `set_item_group` releen el objeto con lock, en rojo, y el cambio en verde.

## 3. Persistencia

- [x] 3.1 Modelos `TransferRecord` y `CustodyEventRecord`, `deleted_at` en `ItemRecord`, y la migración con el `CHECK` de estados, el índice único parcial de pedidos activos, el índice de eventos y el trigger que impide editar o borrar eventos. Verificar con `alembic upgrade head` / `downgrade -1` / `upgrade head` contra la base de desarrollo.
- [x] 3.2 TDD: tests de integración del trigger (un `UPDATE` y un `DELETE` directos sobre un evento fallan) y del índice único parcial (un segundo pedido activo para el mismo objeto falla) en rojo, y la migración en verde.
- [ ] 3.3 TDD: tests de integración de `SqlAlchemyItemRepository` (quién lo tiene sale del último evento, o es el dueño sin eventos; `holder_username` en las vistas; los eliminados no aparecen en `get`, `get_for_update` ni en los listados) en rojo, y la subconsulta del tenedor y el filtro en verde.
- [ ] 3.4 TDD: tests de integración de `SqlAlchemyTransferRepository` y `SqlAlchemyCustodyRepository` (crear, obtener, actualizar, listar los activos del usuario con los nombres) en rojo, y los adaptadores en verde.
- [ ] 3.5 TDD: tests de integración de `SqlAlchemyItemsInPlay` (objeto ajeno en su poder, objeto propio prestado, objeto propio en traspaso, pedido propio en curso, pedido cancelado que no cuenta, objetos de otro grupo que no cuentan) en rojo; el adaptador en verde, cablearlo en `dependencies.py` y borrar `NoItemsYet`.

## 4. API

- [ ] 4.1 TDD: tests de integración de `POST /api/items/{id}/transfers` (201, en cadena, los 409 de S-09 y RN-18, 404 para quien no es miembro) en rojo; `TransferPorts` en `dependencies.py`, los errores nuevos en `STATUS_BY_ERROR`, `adapters/http/transfers.py` y el endpoint en verde.
- [ ] 4.2 TDD: tests de `GET /api/transfers`, `GET /api/transfers/{id}` y la dependencia `InvolvedTransfer` (404 para quien no participa y para el administrador del grupo, `actions` según quién pregunta) en rojo, y los endpoints en verde.
- [ ] 4.3 TDD: tests de `approve`, `reject`, `cancel` y `confirm` por HTTP (el flujo completo de un préstamo y de un traspaso en cadena con `consultar`; los 403 y 409 de cada acción) en rojo, y los endpoints en verde.
- [ ] 4.4 TDD: tests de `holder` en `ItemResponse` (detalle, "Mis objetos" y el listado del grupo tras un préstamo) y del borrado lógico por HTTP (204, 404 después, los eventos siguen en la base) en rojo, y el cambio en verde.
- [ ] 4.5 TDD: tests de integración de RN-08 por HTTP al salir y al ser quitado (objeto ajeno, objeto propio prestado, pedido en curso como quien pide y como dueño) en rojo, y el cambio en verde si hace falta.
- [ ] 4.6 TDD: tests de concurrencia con `asyncio.gather` (dos pedidos al mismo tiempo: un 201 y un 409; cancelar y confirmar al mismo tiempo; pedir y eliminar; pedir y salir del grupo, con los resultados válidos en los dos órdenes) en rojo, y los locks de las decisiones 4 y 5 del diseño en verde.
- [ ] 4.7 Verificar que `test_protected_routes.py` cubre las rutas nuevas sin cambios en `PUBLIC_ROUTES`. Correr `just api-generate`, verificar en el OpenAPI que los endpoints nuevos documentan sus 403, 404 y 409, y commitear `backend/openapi.json` y `frontend/src/api/schema.d.ts`.

## 5. Frontend

- [ ] 5.1 TDD: tests de las etiquetas de estado y de quién lo tiene ("Lo tiene mati") en "Mis objetos", la página del objeto y la sección del grupo en rojo, y los componentes en verde.
- [ ] 5.2 TDD: tests del botón "Pedir prestado" en la página del objeto (aparece solo cuando se puede pedir; al pedir, el objeto se muestra en traspaso; un 409 muestra su mensaje) en rojo; `lib/transfers/` con las claves y la mutación, y el botón en verde.
- [ ] 5.3 TDD: tests de la página "Pedidos" (sin pedidos; un pedido recibido con aprobar, rechazar y cancelar; un pedido hecho con cancelar y, ya aprobado, confirmar; rechazar y cancelar piden confirmación; qué aprobaciones faltan) en rojo; `useMyTransfers`, las mutaciones, los componentes y `app/pedidos/page.tsx` en verde.
- [ ] 5.4 TDD: tests del enlace "Pedidos" del encabezado con la cantidad de pedidos que esperan una respuesta o confirmación del usuario en rojo, y el enlace en verde.

## 6. Cierre

- [ ] 6.1 Probar a mano el flujo con tres usuarios y los dos servidores: pedir un objeto, aprobarlo, confirmar la entrega, pasarlo en cadena a un tercero con `consultar` (las dos aprobaciones en orden inverso), cancelar un traspaso aprobado, rechazar uno, intentar salir del grupo con un pedido en curso y eliminar un objeto que ya se prestó. Borrar las cuentas de prueba al terminar.
- [ ] 6.2 Escribir el ADR 0006 (concurrencia con bloqueos de fila en Postgres), actualizar `CLAUDE.md` (pedidos, cadena de custodia, borrado lógico, locks, RN-08 real, `InvolvedTransfer`) y agregar al issue del cambio 5 los recordatorios para la devolución (`hand_over` al dueño deja el objeto disponible) y el reclamo. Correr `openspec validate pedidos-y-prestamos --strict` y `just check`.
