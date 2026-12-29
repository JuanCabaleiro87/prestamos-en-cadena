# Tasks

## 1. Dominio (sin base)

- [ ] 1.1 TDD: tests de `hand_over` al dueño (queda disponible y sin reclamo) y a otro (queda prestado, con el reclamo intacto), y de `end_transfer` sin tocar el reclamo, en rojo; `reclaimed_at`, `reclaimed` y el cambio en `Item` en verde.
- [ ] 1.2 TDD: tests de `ensure_requestable` con un objeto reclamado (`ItemReclaimedError`, después de los chequeos de S-09) en rojo, y la regla en verde.
- [ ] 1.3 TDD: tests de `reclaim` (prestado queda reclamado; con un pedido en curso lo cancela con el dueño como `closed_by`; quien no es dueño con 403; el dueño que lo tiene, ya reclamado y con devolución en curso con 409, en ese orden) en rojo, y la función en verde.
- [ ] 1.4 TDD: tests de `TransferKind` y `return_item` (devolución aprobada al dueño, objeto en traspaso; con un pedido en curso lo cancela; después de varias manos va al dueño; quien no lo tiene con 403; el dueño con 409; con devolución en curso con 409) y de que el dueño confirma y los dos cancelan una devolución, en rojo, y las funciones en verde.
- [ ] 1.5 TDD: tests de `Item.actions_for` (pedir, devolver y reclamar para el dueño, quien lo tiene y otro miembro, en cada estado, reclamado y con devolución en curso) en rojo; `ItemAction`, `returning` y la función en verde.

## 2. Puertos y casos de uso

- [ ] 2.1 Sumar `get_active_for_item_for_update` a `TransferRepository` y `returning` a lo que devuelve `ItemRepository`. Actualizar los fakes de `tests/fakes.py` (registrar el lock en `db.locks`, derivar `returning` de los traspasos en memoria) y verificar con pyright que cumplen sus puertos.
- [ ] 2.2 TDD: tests de `reclaim_item` (bloquea el objeto y después el traspaso en curso; cancela el pedido; marca el objeto) en rojo, y el caso de uso en `application/transfers.py` en verde.
- [ ] 2.3 TDD: tests de `return_item` (mismo orden de locks; cancela el pedido y crea la devolución) y de `confirm_transfer` sobre una devolución (evento al dueño, objeto disponible y sin reclamo) en rojo, y el caso de uso en verde.

## 3. Persistencia

- [ ] 3.1 `kind` en `TransferRecord` y `reclaimed_at` en `ItemRecord`, y la migración con el `server_default`, los dos `CHECK`. Verificar con `alembic upgrade head` / `downgrade -1` / `upgrade head` y `alembic check`.
- [ ] 3.2 TDD: tests de integración del `CHECK` de devoluciones (una devolución a alguien que no es el dueño falla) y de los repositorios (`kind` y `reclaimed_at` se guardan y se leen; `returning` en `get`, `get_for_update` y las vistas; `get_active_for_item_for_update`) en rojo, y los adaptadores en verde.

## 4. API

- [ ] 4.1 TDD: tests de integración de `POST /api/items/{id}/reclaim` (200 con el objeto reclamado; cancela el pedido en curso; 403 para quien lo tiene y para el administrador; los 409) en rojo; los errores en `STATUS_BY_ERROR` y el endpoint en verde.
- [ ] 4.2 TDD: tests de `POST /api/items/{id}/return` (201 con la devolución; cancela un pedido; 403 para otro miembro y para el dueño que no lo tiene; 404 para quien no ve el objeto; 409 con devolución en curso) y del flujo completo por HTTP (prestar, reclamar, devolver, confirmar, el objeto disponible y eliminable, la cadena con dos eventos) en rojo, y el endpoint en verde.
- [ ] 4.3 TDD: tests de `reclaimed` y `actions` en `ItemResponse` (detalle, "Mis objetos" y el listado del grupo) y de `kind` en `TransferResponse` en rojo, y los modelos de respuesta en verde.
- [ ] 4.4 TDD: tests de concurrencia con `asyncio.gather` (reclamo y confirmación, reclamo y devolución, dos devoluciones) con resultados válidos en los dos órdenes, en rojo si hace falta, y los locks en verde.
- [ ] 4.5 Verificar que `test_protected_routes.py` cubre las rutas nuevas sin cambios en `PUBLIC_ROUTES`. Correr `just api-generate` y commitear `backend/openapi.json` y `frontend/src/api/schema.d.ts`.

## 5. Frontend

- [ ] 5.1 TDD: tests de la marca "Reclamado" en "Mis objetos", la sección del grupo y la página del objeto en rojo, y los componentes en verde.
- [ ] 5.2 TDD: tests de los botones de la página del objeto a partir de `actions` ("Pedir prestado" sin `canRequest`, "Devolver" con su confirmación, "Reclamar" con el aviso de RN-24b; cancelar el aviso no reclama; un 409 muestra su mensaje) en rojo, y los botones en verde.
- [ ] 5.3 TDD: tests de las tarjetas de devolución en "Pedidos" (textos para el dueño y para quien devuelve, confirmar y cancelar, el contador del encabezado) en rojo, y los componentes en verde.

## 6. Cierre

- [ ] 6.1 Probar a mano con tres usuarios y los dos servidores: prestar un objeto, pasarlo a un tercero, reclamarlo con un pedido en curso (el pedido se cancela), intentar pedirlo reclamado, devolverlo, cancelar la devolución, devolverlo de nuevo, confirmarlo y eliminarlo. Borrar los datos de prueba al terminar.
- [ ] 6.2 Actualizar el ADR 0006 (orden de locks de reclamar y devolver) y `CLAUDE.md` (devolución como `Transfer` de tipo `RETURN`, `reclaimed_at`, `Item.actions_for`). Correr `openspec validate devolucion-y-reclamo --strict` y `just check`.
