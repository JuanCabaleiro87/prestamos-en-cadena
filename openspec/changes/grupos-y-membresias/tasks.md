# Tasks

## 1. Dominio (sin base)

- [x] 1.1 TDD: tests de `normalize_group_name` y `normalize_group_description` (quitan espacios, largos 3 a 50 y hasta 300, descripción vacía como `None`) en rojo, y `domain/groups.py` con `Group`, `Membership`, las constantes y los errores en verde.
- [x] 1.2 TDD: tests de `ensure_can_leave` (el administrador no puede, un miembro sí) y `ensure_nothing_in_play` (con y sin objetos en juego) en rojo, y las reglas con `AdminCannotLeaveError` y `MemberHasItemsInPlayError` en verde.
- [ ] 1.3 TDD: tests de la máquina de estados de `Invitation` (`accept`, `reject` y `cancel` desde `PENDING` registran `responded_at`; cualquier transición desde un estado final lanza `InvitationNotPendingError`; la original no cambia) en rojo, y `domain/invitations.py` en verde.

## 2. Puertos y casos de uso de grupos

- [ ] 2.1 Crear los puertos `GroupRepository`, `InvitationRepository` e `ItemsInPlay`, sumar `search_candidates` a `UserRepository` y agregar sus fakes en memoria a `tests/fakes.py`. Verificar con pyright que cada fake cumple su puerto y que `tests/architecture` sigue en verde.
- [ ] 2.2 TDD: tests de `create_group` (el creador queda como administrador y como miembro, datos normalizados) y `list_my_groups` (solo los propios, con la marca de administrador y la cantidad de miembros, por nombre) en rojo, y los casos de uso en verde.
- [ ] 2.3 TDD: tests de `get_member_group` y `get_admin_group` (no miembro y grupo inexistente dan el mismo `GroupNotFoundError`; miembro común da `NotGroupAdminError`) en rojo, y los casos de uso en verde.
- [ ] 2.4 TDD: tests de `get_group_detail` (administrador primero, después por fecha de entrada) y `edit_group` (campos ausentes no cambian, `""` borra la descripción, mismas validaciones) en rojo, y los casos de uso en verde.

## 3. Casos de uso de membresías

- [ ] 3.1 TDD: tests de `search_candidates` (texto de menos de 2 caracteres, hasta 10, excluye al administrador, a los miembros y a los invitados pendientes) con fakes en rojo, y el caso de uso en verde.
- [ ] 3.2 TDD: tests de `invite_user` (usuario inexistente, ya miembro, ya invitado, invitación creada, volver a invitar después de un rechazo) y `cancel_invitation` (pendiente, ya respondida, de otro grupo) en rojo, y los casos de uso en verde.
- [ ] 3.3 TDD: tests de `list_my_invitations`, `accept_invitation` (pasa a ser miembro; invitación ajena da `InvitationNotFoundError`; ya respondida da `InvitationNotPendingError`) y `reject_invitation` en rojo, y los casos de uso en verde.
- [ ] 3.4 TDD: tests de `remove_member` y `leave_group` (sin objetos en juego; el administrador no puede salir ni quitarse; con el fake de `ItemsInPlay` en `True` se rechaza; quitar a alguien que no es miembro da `MemberNotFoundError`) en rojo, y los casos de uso en verde.

## 4. Persistencia

- [ ] 4.1 Crear `GroupRecord`, `MembershipRecord` e `InvitationRecord`, y la migración con `alembic revision --autogenerate -m "groups memberships invitations"`, revisada a mano (`CHECK` del estado e índice único parcial de pendientes). Verificar que el test que compara los modelos con la base migrada pasa de rojo a verde, y aplicar la migración en `prestamos`.
- [ ] 4.2 TDD: tests de integración de `SqlAlchemyGroupRepository` (alta con membresía, listado con cantidad de miembros, miembros ordenados, quitar miembro; la membresía duplicada falla) en rojo, y el repositorio en verde.
- [ ] 4.3 TDD: tests de integración de `SqlAlchemyInvitationRepository` (una segunda pendiente da `AlreadyInvitedError` sin romper la transacción; después de responderla se puede crear otra; `get_for_update` bloquea la fila) en rojo, y el repositorio en verde.
- [ ] 4.4 TDD: tests de integración de `search_candidates` en `SqlAlchemyUserRepository` (coincidencia parcial sin distinguir mayúsculas, `_` y `%` literales, exclusiones, límite y orden) en rojo, y la consulta con `NOT EXISTS` en verde.
- [ ] 4.5 Agregar el adaptador `NoItemsYet` en `adapters/persistence/items_in_play.py`, con su test (siempre `False`) y un docstring que dice que el cambio 4 lo reemplaza por la consulta real.

## 5. API

- [ ] 5.1 Conectar los adaptadores nuevos en `dependencies.py` y sumar los errores a `STATUS_BY_ERROR`. TDD: tests de las dependencias `MemberGroup` y `AdminGroup` con rutas de prueba registradas solo en el test (404 para el no miembro y para un id inexistente, 403 para el miembro común, 404 para el miembro quitado) en rojo, y las dependencias en verde.
- [ ] 5.2 TDD: tests de integración de `POST`, `GET` y `PATCH` de `/api/groups` (201, 422 con datos inválidos, listado propio, detalle, edición solo del administrador) en rojo, y el router `groups` en verde, incluido en el router protegido.
- [ ] 5.3 TDD: tests de integración de la búsqueda y las invitaciones del grupo (candidatos, invitar, 404 y 409, pendientes, cancelar y cancelar algo ya respondido) en rojo, y los endpoints en verde.
- [ ] 5.4 TDD: tests de integración de `/api/invitations` (listar las propias, aceptar, rechazar, 404 para una ajena, 409 para una ya respondida) en rojo, y el router `invitations` en verde.
- [ ] 5.5 TDD: tests de integración de quitar y salir (204, el administrador no puede, el miembro deja de ver el grupo, y con `ItemsInPlay` reemplazado por un fake en `True` responde 409) en rojo, y los endpoints en verde.
- [ ] 5.6 TDD: tests de concurrencia contra la base real con `asyncio.gather` (dos invitaciones simultáneas al mismo usuario: un 201 y un 409; aceptar y cancelar a la vez: un éxito, un 409 y la membresía solo si ganó la aceptación) en rojo, y los ajustes necesarios en verde.
- [ ] 5.7 Verificar que `test_protected_routes` sigue en verde sin agregar rutas públicas, y que el OpenAPI documenta los códigos 403, 404 y 409 de cada endpoint. Correr `just api-generate` y commitear los dos archivos.

## 6. Frontend

- [ ] 6.1 Leer en `node_modules/next/dist/docs/` cómo se leen los parámetros de una ruta dinámica en Next 16. Agregar el `AlertDialog` de shadcn con el CLI, y las reglas de zod del grupo en `lib/groups/`.
- [ ] 6.2 TDD con MSW: tests de la página inicial (lista de grupos con marca de administrador y cantidad de miembros, estado vacío, enlace a crear) en rojo, y la página en verde.
- [ ] 6.3 TDD: tests del formulario de grupo nuevo (errores junto a cada campo sin enviar el pedido, envío válido que lleva a `/grupos/{id}`, error del backend) en rojo, y `/grupos/nuevo` en verde.
- [ ] 6.4 TDD: tests de la página del grupo como miembro común (miembros, botón para salir con confirmación que lleva a `/`, mensaje del backend si no puede salir, 404 con el mensaje de grupo inexistente) en rojo, y `/grupos/[id]` en verde.
- [ ] 6.5 TDD: tests de la página del grupo como administrador (editar nombre y descripción, buscar desde 2 caracteres, invitar, ver y cancelar pendientes, quitar con confirmación) en rojo, y las secciones de administración en verde.
- [ ] 6.6 TDD: tests de `/invitaciones` (lista, aceptar, rechazar, estado vacío) y del enlace del encabezado con la cantidad de pendientes en rojo, y la página y el enlace en verde.

## 7. Cierre

- [ ] 7.1 Escribir el ADR 0005: autorización por recurso con dependencias, y 404 para el que no es miembro frente a 403 para el miembro común.
- [ ] 7.2 Probar a mano el flujo con dos usuarios y los dos servidores: crear un grupo, buscar e invitar, aceptar desde la otra cuenta, ver el grupo desde las dos, que el miembro común no vea la administración, salir, volver a invitar, rechazar y quitar. Borrar las cuentas de prueba al terminar.
- [ ] 7.3 Actualizar `CLAUDE.md` (`MemberGroup` y `AdminGroup`, el puerto `ItemsInPlay` pendiente del cambio 4) y agregar al issue del cambio 4 el recordatorio de reemplazar `NoItemsYet`. Correr `openspec validate grupos-y-membresias --strict` y `just check`.
