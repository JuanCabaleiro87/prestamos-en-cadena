# Design

## Context

El cambio 1 dejó armado el patrón de capas: dominio puro, casos de uso que reciben puertos, adaptadores conectados con `Depends` en `adapters/http/dependencies.py`, errores de dominio traducidos a HTTP con `STATUS_BY_ERROR`, una transacción por request y un router protegido donde toda ruta nueva exige sesión. Este cambio es el primero que repite ese patrón con recursos propios (grupos, membresías e invitaciones), y el primero con autorización por recurso (RN-02).

Decisiones tomadas con el usuario antes de este diseño:

- El grupo tiene nombre (3 a 50 caracteres) y descripción opcional (hasta 300), y los nombres se pueden repetir.
- La búsqueda de usuarios es por parte del nombre: al menos 2 caracteres y hasta 10 resultados.
- Hay como mucho una invitación pendiente por usuario y grupo. El administrador la puede cancelar, no vencen, y se puede volver a invitar a quien rechazó, salió o fue quitado.
- La regla de RN-08 queda en el dominio desde ahora, con un puerto que por ahora responde que no hay objetos en juego.

## Goals / Non-Goals

**Goals:**

- Que los cambios 3 a 7 pidan "miembro del grupo" o "administrador del grupo" con una sola dependencia, como hoy piden `CurrentUser`.
- Mostrar una máquina de estados chica y explícita en el dominio (la invitación), como anticipo de la del objeto en el cambio 4.
- Resolver las carreras con la base (índices únicos y bloqueos de fila), no con verificaciones previas en Python.
- Dejar listo el punto donde el cambio 4 conecta la consulta real de RN-08, sin tocar los casos de uso.

**Non-Goals:**

- Eliminar grupos y traspasar la administración (fuera del MVP).
- Notificaciones de invitación recibida, aceptada o rechazada, y de miembro que sale (cambio 7). Acá el invitado ve sus invitaciones en una página.
- Lo que pasa con los objetos de un miembro que sale o es quitado: con RN-08 eso no puede pasar con objetos en juego, y los objetos que siguen en el grupo son del cambio 3.
- Paginación de listados: con los volúmenes de un grupo de amigos no hace falta.

## Decisions

**Dominio (`domain/groups.py`).** Solo usa la stdlib:

- `Group`: `dataclass(frozen=True)` con `id`, `name`, `description: str | None`, `admin_id` y `created_at`. El administrador se guarda en el grupo y además tiene su fila en `memberships`, así "miembros del grupo" es una sola consulta y "es administrador" se responde sin otra tabla.
- `Membership`: `group_id`, `user_id` y `joined_at`.
- `normalize_group_name(raw)` y `normalize_group_description(raw)` quitan los espacios, validan el largo y devuelven `None` si la descripción queda vacía. Las constantes (`GROUP_NAME_MIN_LENGTH = 3`, `GROUP_NAME_MAX_LENGTH = 50`, `GROUP_DESCRIPTION_MAX_LENGTH = 300`) las usa también el esquema de Pydantic.
- `ensure_can_leave(group, user_id)` lanza `AdminCannotLeaveError` si el usuario es el administrador (RN-08a). Se usa al salir y al quitar, porque "el administrador se quita a sí mismo" es la misma situación.
- `ensure_nothing_in_play(has_items_in_play: bool)` lanza `MemberHasItemsInPlayError` (RN-08). La regla es trivial hoy, pero queda con nombre, mensaje y tests en el dominio. El cambio 4 solo cambia de dónde sale el booleano.

**La invitación como máquina de estados (`domain/invitations.py`).** `Invitation` es un `dataclass(frozen=True)` con `id`, `group_id`, `invitee_id`, `invited_by`, `status`, `created_at` y `responded_at`. `InvitationStatus` es un `StrEnum` con `PENDING`, `ACCEPTED`, `REJECTED` y `CANCELLED`. Las transiciones son métodos que devuelven una invitación nueva (con `dataclasses.replace`) y lanzan `InvitationNotPendingError` si la invitación no está pendiente:

```
PENDING ──accept()──▶ ACCEPTED
   │ ├────reject()──▶ REJECTED
   │ └────cancel()──▶ CANCELLED
(todos los estados finales son finales: ninguna transición sale de ellos)
```

Así la regla "solo se responde una invitación pendiente" vive en un solo lugar y se prueba sin base. Las invitaciones respondidas no se borran: quedan como historial y permiten volver a invitar.

**Errores de dominio nuevos y su código HTTP.** Se suman a `STATUS_BY_ERROR`:

| Error | HTTP | Cuándo |
|---|---|---|
| `InvalidGroupNameError`, `InvalidGroupDescriptionError` | 422 | datos del grupo inválidos |
| `GroupNotFoundError` | 404 | el grupo no existe o el usuario no es miembro |
| `NotGroupAdminError` | 403 | un miembro común intenta administrar |
| `UserNotFoundError` | 404 | se invita a un usuario que no existe |
| `MemberNotFoundError` | 404 | se quita a alguien que no es miembro |
| `InvitationNotFoundError` | 404 | la invitación no existe o es de otro |
| `AlreadyMemberError`, `AlreadyInvitedError` | 409 | invitación repetida |
| `InvitationNotPendingError` | 409 | se responde o cancela algo ya resuelto |
| `AdminCannotLeaveError`, `MemberHasItemsInPlayError` | 409 | RN-08a y RN-08 |

**Autorización por recurso: 404 para el que no es miembro y 403 para el miembro común (ADR 0005).** Al que no es miembro el grupo no le existe: si respondiera 403, le estaría confirmando que ese id es un grupo. Al miembro común sí se le dice 403, porque ya sabe que el grupo existe. La decisión vive en dos casos de uso chicos de `application/groups.py`:

- `get_member_group(group_id, user, *, groups)` devuelve el `Group` si el usuario es miembro, y si no lanza `GroupNotFoundError`.
- `get_admin_group(group_id, user, *, groups)` hace lo mismo y además lanza `NotGroupAdminError` si no es el administrador.

En `dependencies.py` se envuelven como dependencias que leen el `group_id` de la ruta: `MemberGroup = Annotated[Group, Depends(member_group)]` y `AdminGroup = Annotated[Group, Depends(admin_group)]`. Un endpoint de administración queda así: `async def invite(group: AdminGroup, body: InviteRequest, ...)`. El endpoint no repite la verificación y no se puede olvidar, porque sin la dependencia no tiene el grupo. La lógica queda en `application/` y se prueba con fakes, y la dependencia solo la conecta. Se descarta verificar dentro de cada caso de uso de escritura: obligaría a repetir la búsqueda del grupo en todos.

**Puertos nuevos (`ports/groups.py`).**

- `GroupRepository`: `add(group)`, `update(group)`, `get(group_id)`, `list_for_member(user_id)` (devuelve el grupo, si es administrador y la cantidad de miembros), `get_membership(group_id, user_id)`, `list_members(group_id)` (con el nombre de usuario), `add_member(membership)` y `remove_member(group_id, user_id)`.
- `InvitationRepository`: `add(invitation)` (lanza `AlreadyInvitedError` si ya hay una pendiente), `get_for_update(invitation_id)`, `save(invitation)`, `list_pending_for_group(group_id)` y `list_pending_for_invitee(user_id)` (con el nombre del grupo y de quien invitó).
- `UserRepository` suma `search_candidates(group_id, text, limit)`.
- `ItemsInPlay`: `has_items_in_play(group_id, user_id) -> bool`. Por ahora lo implementa `NoItemsYet`, un adaptador que siempre responde `False`, con un docstring que dice que el cambio 4 lo reemplaza. Va en `adapters/persistence/items_in_play.py`, donde va a estar la consulta real.

Los listados devuelven dataclasses de lectura (`GroupSummary`, `MemberView`, `PendingInvitation`), no las entidades, porque juntan datos de varias tablas.

**Casos de uso (`application/groups.py` y `application/memberships.py`).** Siguen la forma del cambio 1, funciones `async` con los puertos por nombre. Los de membresías usan hasta cinco puertos, más que el máximo de parámetros que permite Ruff (PLR0913), así que los reciben agrupados en un dataclass `MembershipPorts` (`users`, `groups`, `invitations`, `items_in_play` y `clock`) como `ports=`. Es el equivalente en la aplicación de `AuthPorts` en la capa HTTP. (Decidido al aplicar.)

- `create_group`, `list_my_groups`, `get_group_detail` y `edit_group`.
- `search_candidates`, `invite_user`, `list_group_invitations` y `cancel_invitation`.
- `list_my_invitations`, `accept_invitation` y `reject_invitation`.
- `remove_member` y `leave_group`.

`invite_user` busca al usuario por nombre, verifica que no sea miembro y crea la invitación. Si ya hay una pendiente, decide el índice de la base. `accept_invitation` lee la invitación bloqueada, verifica que sea del usuario (si no, `InvitationNotFoundError`), aplica `accept()` y agrega la membresía, todo en la misma transacción del request.

**Persistencia.** Una migración (`-m "groups memberships invitations"`) crea tres tablas:

- `groups`: `id`, `name`, `description` nullable, `admin_id` (FK a `users`) y `created_at`.
- `memberships`: clave primaria compuesta `(group_id, user_id)`, que impide una membresía duplicada aunque dos aceptaciones lleguen juntas. Tiene `joined_at` y FKs a `groups` y `users`.
- `invitations`: `id`, `group_id`, `invitee_id`, `invited_by`, `status` (texto con un `CHECK` de los cuatro valores), `created_at` y `responded_at`. Tiene un **índice único parcial** `(group_id, invitee_id) WHERE status = 'pending'`. Solo puede haber una pendiente por par, pero las respondidas no cuentan, así se puede volver a invitar. El repositorio traduce la violación de ese índice a `AlreadyInvitedError`, igual que `UsernameTakenError` en el cambio 1, con un savepoint.

**Concurrencia.** Las carreras de este cambio se resuelven en Postgres:

- Dos invitaciones simultáneas: decide el índice único parcial.
- Aceptar y cancelar a la vez: `get_for_update` hace `SELECT ... FOR UPDATE` sobre la invitación. El segundo pedido espera al primero, y al seguir ve la invitación ya resuelta y lanza `InvitationNotPendingError`.
- Dos aceptaciones del mismo invitado: el bloqueo las ordena, y la clave primaria de `memberships` es la red de seguridad.

Los tests de concurrencia corren dos requests con `asyncio.gather` contra la base real, como el del registro duplicado del cambio 1.

**Búsqueda de candidatos.** Los nombres se guardan en minúsculas, así que la búsqueda pasa el texto a minúsculas y usa `LIKE '%texto%'`. `_` y `%` son comodines de `LIKE` y `_` es válido en un nombre de usuario, así que se escapan (con `ESCAPE '\'`) para que "a_b" no encuentre "axb". Las exclusiones (el administrador, los miembros y las invitaciones pendientes) van en la misma consulta con `NOT EXISTS`. Sin índice de trigramas: con pocos usuarios, un `LIKE` sobre la tabla alcanza, y `pg_trgm` se agrega si hiciera falta.

**API.** Se agrega un router `groups` y otro `invitations` al router protegido:

| Método y ruta | Quién | Respuesta |
|---|---|---|
| `POST /api/groups` | cualquiera | 201 grupo |
| `GET /api/groups` | cualquiera | sus grupos |
| `GET /api/groups/{id}` | miembro | detalle con miembros |
| `PATCH /api/groups/{id}` | admin | grupo |
| `GET /api/groups/{id}/candidates?q=` | admin | hasta 10 usuarios |
| `POST /api/groups/{id}/invitations` | admin | 201 invitación (cuerpo: `username`) |
| `GET /api/groups/{id}/invitations` | admin | pendientes |
| `DELETE /api/groups/{id}/invitations/{invitation_id}` | admin | 204 |
| `DELETE /api/groups/{id}/members/{user_id}` | admin | 204 |
| `POST /api/groups/{id}/leave` | miembro | 204 |
| `GET /api/invitations` | cualquiera | sus pendientes |
| `POST /api/invitations/{id}/accept` | invitado | 200 grupo |
| `POST /api/invitations/{id}/reject` | invitado | 204 |

Cancelar es un `DELETE` porque, para el administrador, la invitación deja de existir. En la base queda con estado `cancelled`. `PATCH` acepta `name` y `description` opcionales, y un campo ausente no cambia. Para borrar la descripción se manda `""`, que se normaliza a `None`.

**Frontend.**

- `/` lista los grupos ("Tus grupos"), con un estado vacío con humor y el botón "Crear grupo".
- `/grupos/nuevo` tiene el formulario, con React Hook Form + zod y las mismas reglas. Al crear, lleva a `/grupos/{id}`.
- `/grupos/[id]` muestra el detalle. Para el administrador suma la edición, la búsqueda con resultados mientras escribe (con un `useDeferredValue` y a partir de 2 caracteres), las invitaciones pendientes con "Cancelar" y "Quitar" en cada miembro. Para el miembro común, "Salir del grupo". Si el backend responde 404, muestra "Ese grupo no existe (o no sos parte)".
- `/invitaciones` muestra las invitaciones recibidas con "Aceptar" y "Rechazar". El encabezado suma un enlace "Invitaciones" con la cantidad de pendientes.
- Las confirmaciones usan el `AlertDialog` de shadcn (sobre Base UI), que se agrega con el CLI.
- Las queries de TanStack se invalidan después de cada acción: al aceptar, la de invitaciones y la de grupos.
- Las páginas con `[id]` leen el parámetro como indica la guía de Next 16 en `node_modules/next/dist/docs/`, que se consulta antes de escribirlas.

## Risks / Trade-offs

- [RN-08 parece cumplida pero todavía no protege nada] → El adaptador `NoItemsYet` siempre responde `False`. La regla está probada en el dominio y en los casos de uso con un fake que responde `True`, y el cambio 4 tiene una tarea explícita para reemplazar el adaptador. Su docstring lo dice, y el issue del cambio 4 lo recuerda.
- [La búsqueda permite listar usuarios de a poco] → Solo la puede usar quien administra un grupo, pide 2 caracteres, devuelve 10 y solo el nombre, y pasa por el límite general de requests. Para una app entre amigos alcanza. Si hiciera falta, se cambia a nombre exacto sin tocar el resto.
- [El administrador no puede irse nunca] → Sin traspaso de la administración ni eliminación de grupos (fuera del MVP), un administrador queda atado a su grupo. Es lo que dice RN-08a, y el mensaje de error lo explica.
- [Un `FOR UPDATE` más por respuesta a una invitación] → Es una fila y una transacción corta. Es el mismo patrón que van a usar los pedidos de objetos, así que conviene probarlo acá con algo chico.
- [404 en vez de 403 complica depurar] → Los logs del request registran la ruta y el código. El test de autorización cubre los dos casos explícitamente.
