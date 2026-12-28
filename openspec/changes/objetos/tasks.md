# Tasks

## 1. Dominio (sin base)

- [x] 1.1 TDD: tests de `normalize_item_name` y `normalize_item_description` (quitan espacios, largos 2 a 60 y hasta 300, descripción vacía como `None`) en rojo, y `domain/items.py` con las constantes y los errores en verde.
- [x] 1.2 TDD: tests de `normalize_image_url` (vacía como `None`, http y https válidas, sin esquema, otro esquema, sin host y de más de 500 caracteres lanzan `InvalidImageUrlError`) en rojo, y la validación en verde.
- [x] 1.3 TDD: tests de `ensure_with_owner` (pasa con `AVAILABLE`, lanza `ItemNotWithOwnerError` con `LENT` e `IN_TRANSFER`) en rojo, y `ItemState`, `Item`, `Category` y la regla en verde.

## 2. Puertos y casos de uso

- [x] 2.1 Crear los puertos `CategoryRepository` e `ItemRepository` (con `remove_from_group`) y sus fakes en memoria en `tests/fakes.py`. Verificar con pyright que cada fake cumple su puerto y que `tests/architecture` sigue en verde.
- [x] 2.2 TDD: tests de `list_categories` y `create_item` (nace disponible, con `consultar` verdadero por defecto, datos normalizados, categoría inexistente lanza `UnknownCategoryError`, grupo ajeno lanza `GroupNotFoundError`) en rojo, y los casos de uso en verde.
- [x] 2.3 TDD: tests de `get_visible_item` y `get_owned_item` (dueño, miembro del grupo, no miembro con 404, objeto sin grupo ajeno con 404, miembro que no es dueño con `NotItemOwnerError`) en rojo, y los casos de uso en verde.
- [x] 2.4 TDD: tests de `list_my_items` (solo los propios, por nombre, con el grupo) y `list_group_items` (solo los del grupo, por nombre, con el dueño) en rojo, y los casos de uso en verde.
- [x] 2.5 TDD: tests de `edit_item` (campos ausentes quedan igual, `""` borra descripción e imagen, permitido en cualquier estado) en rojo, y el caso de uso en verde.
- [x] 2.6 TDD: tests de `set_item_group` (poner, cambiar y quitar; grupo ajeno con 404; objeto `LENT` con `ItemNotWithOwnerError`) y `delete_item` (disponible se borra; `LENT` lanza `ItemNotWithOwnerError`) en rojo, y los casos de uso en verde.
- [ ] 2.7 TDD: tests de `leave_group` y `remove_member` que verifican que los objetos del miembro en ese grupo quedan sin grupo y los de otros grupos no cambian, en rojo; sumar `items` a `MembershipPorts` y el paso en `_remove_if_nothing_in_play` en verde.

## 3. Persistencia

- [ ] 3.1 Modelos `CategoryRecord` e `ItemRecord` y la migración con el seed de las 12 categorías, el `CHECK` de estados y los índices. Excluir `categories` del `TRUNCATE` de los tests (`SEED_TABLES`). Verificar con un test de integración que la migración deja las categorías en orden y con `alembic upgrade head` / `downgrade -1` / `upgrade head` contra la base de desarrollo.
- [ ] 3.2 TDD: tests de integración de `SqlAlchemyCategoryRepository` (listado en orden, `get` por slug) y de `SqlAlchemyItemRepository` (crear, obtener, listar del dueño con el nombre del grupo, listar del grupo con el dueño, actualizar, borrar y `remove_from_group`) en rojo, y los adaptadores en verde.

## 4. API

- [ ] 4.1 TDD: tests de integración de `GET /api/categories` y `POST /api/items` (201, valores por defecto, 422 sin repetir el `input`, 404 con un grupo ajeno) en rojo; las dependencias de los repositorios, los errores nuevos en `STATUS_BY_ERROR` y los endpoints en verde.
- [ ] 4.2 TDD: tests de `GET /api/items`, `GET /api/items/{id}` y `GET /api/groups/{id}/items`, con la visibilidad de control-de-acceso (dueño, miembro, no miembro con 404, ex miembro con 404) en rojo; las dependencias `VisibleItem` y los endpoints en verde.
- [ ] 4.3 TDD: tests de `PATCH /api/items/{id}`, `PUT /api/items/{id}/group` y `DELETE /api/items/{id}` (dueño; miembro y administrador del grupo con 403; objeto guardado como `lent` con 409 al moverlo o borrarlo) en rojo; la dependencia `OwnedItem` y los endpoints en verde.
- [ ] 4.4 TDD: tests de integración de salir y quitar miembros que verifican que los objetos del miembro quedan sin grupo, en rojo, y el cableado de `MembershipPorts` en verde. Verificar que `test_protected_routes.py` cubre las rutas nuevas sin cambios en `PUBLIC_ROUTES`.
- [ ] 4.5 Correr `just api-generate` y verificar en el OpenAPI que los endpoints nuevos documentan sus 403, 404, 409 y 422. Commitear `backend/openapi.json` y `frontend/src/api/schema.d.ts`.

## 5. Frontend

- [ ] 5.1 TDD: tests del esquema zod del objeto (largos, imagen http o https, vacía permitida) en rojo, y `lib/items/item.ts` con el esquema, las constantes y las claves de query, y `lib/items/queries.ts` (`useMyItems`, `useItem`, `useGroupItems`, `useCategories`) en verde.
- [ ] 5.2 TDD: tests de la página "Mis objetos" (sin objetos, con objetos y su grupo) y del enlace del encabezado en rojo; el componente, `app/objetos/page.tsx` y el enlace en verde.
- [ ] 5.3 TDD: tests del formulario de objeto nuevo (errores junto a cada campo, `consultar` marcado por defecto, envío y redirección a la página del objeto) en rojo; el formulario y `app/objetos/nuevo/page.tsx` en verde.
- [ ] 5.4 TDD: tests de la página del objeto para el dueño (editar, cambiar de grupo entre los suyos o "Sin grupo", eliminar con confirmación y volver a "Mis objetos") y para un miembro (sin controles), y del objeto inexistente, en rojo; los componentes y `app/objetos/[id]/page.tsx` (con `params` dentro de un `<Suspense>`) en verde.
- [ ] 5.5 TDD: tests de la sección "Objetos del grupo" (con objetos, sin objetos, imagen que no carga) en rojo, y la sección en la página del grupo en verde.

## 6. Cierre

- [ ] 6.1 Probar a mano el flujo con dos usuarios y los dos servidores: cargar objetos con y sin imagen, ponerlos en un grupo, verlos desde el otro miembro, intentar editar uno ajeno, cambiarlo de grupo, quitarlo, eliminarlo, y salir del grupo con objetos para ver que quedan sin grupo. Borrar las cuentas de prueba al terminar.
- [ ] 6.2 Actualizar `CLAUDE.md` (`VisibleItem` y `OwnedItem`, el seed excluido del `TRUNCATE`, el estado del objeto) y agregar al issue del cambio 4 los recordatorios de la decisión 5 y la 6 del diseño. Correr `openspec validate objetos --strict` y `just check`.
