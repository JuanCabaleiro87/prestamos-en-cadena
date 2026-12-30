# Tasks

## 1. Dominio (sin base)

- [x] 1.1 TDD: tests de `days_between` (menos de 24 h es 0, 47 días y 5 horas es 47) y de `custody_chain` (sin eventos un tramo del dueño desde la creación; con eventos, los tramos del más reciente al más viejo, el actual sin fin; una devolución abre un tramo del dueño) en rojo, y `CustodyStretch` y las funciones en `domain/custody.py` en verde.

## 2. Puertos y casos de uso

- [x] 2.1 Sumar `list_for_item` a `CustodyRepository` (con `CustodyEntry`) y `held_since` como dato derivado de `Item`. Actualizar los fakes de `tests/fakes.py` y verificar con pyright que cumplen sus puertos.
- [x] 2.2 TDD: tests de `view_custody_chain` (tramos con nombres y días según el reloj) en rojo, y `application/custody.py` en verde.

## 3. Persistencia

- [x] 3.1 TDD: tests de integración de `list_for_item` (en orden, con el nombre de quien lo recibió, solo los del objeto) y de `held_since` en `get` y en las vistas (la fecha del último evento, o la creación sin eventos) en rojo, y los adaptadores en verde.

## 4. API

- [ ] 4.1 TDD: tests de integración de `GET /api/items/{id}/custody` (tramos de un objeto prestado en cadena y devuelto, días con el reloj fijo, 403 para un miembro y para el administrador, 404 para quien no ve el objeto) en rojo, y el endpoint en verde.
- [ ] 4.2 TDD: tests de `held_days` en `ItemResponse` (el dueño lo ve en el detalle y en "Mis objetos" con el reloj fijo; `null` si lo tiene él; `null` para un miembro del grupo) en rojo, y el cambio en verde.
- [ ] 4.3 Verificar que `test_protected_routes.py` cubre la ruta nueva sin cambios en `PUBLIC_ROUTES`. Correr `just api-generate` y commitear `backend/openapi.json` y `frontend/src/api/schema.d.ts`.

## 5. Frontend

- [ ] 5.1 TDD: tests del texto del contador ("desde hoy", 1 día, 47 días, el remate desde 60) en rojo, y la función en `lib/items/` en verde.
- [ ] 5.2 TDD: tests del contador en "Mis objetos" y en la página del objeto (solo con `held_days`) en rojo, y los componentes en verde.
- [ ] 5.3 TDD: tests de la sección "Historial" (tramos con persona, fechas y días; "vos" para el dueño; el actual marcado; no aparece para un miembro) en rojo; la consulta, el componente y su lugar en la página del objeto en verde.

## 6. Cierre

- [ ] 6.1 Probar a mano con tres usuarios y los dos servidores: prestar un objeto, pasarlo a un tercero, devolverlo, y ver el historial y el contador como dueño y como miembro. Borrar los datos de prueba al terminar.
- [ ] 6.2 Actualizar `CLAUDE.md` (tramos, `held_since`, `held_days`, el endpoint de la cadena). Correr `openspec validate cadena-de-custodia --type change --strict` y `just check`.
