# Proposal

## Why

Los objetos ya están en los grupos (cambio 3), pero todavía nadie los puede pedir. Este cambio agrega el corazón de la app: pedir un objeto, aprobar el pedido, entregarlo y confirmar que llegó, con traspasos en cadena sin volver al dueño. También nace la cadena de custodia, que registra cada cambio de mano y de la que se deduce quién tiene cada objeto. Cubre RN-14 y RN-17 a RN-23a (las notificaciones de RN-23 llegan en el cambio 7), con S-09 confirmado, y completa RN-08 con datos reales.

## What Changes

- **Pedir un objeto** (RN-17 a RN-19a): un miembro del grupo del objeto lo pide y el pedido le llega a quien lo tiene en ese momento, sea el dueño o no. Al pedirse, el objeto pasa a "en traspaso", y hay un solo pedido activo por objeto: si dos personas lo piden a la vez, solo una lo consigue. No se puede pedir un objeto propio ni uno que uno ya tiene (S-09).
- **Aprobaciones** (RN-19, RN-20, RN-20a): quien tiene el objeto acepta o rechaza. Si no es el dueño y `consultar` es verdadero, el dueño también tiene que aprobar, en paralelo y en cualquier orden. Si cualquiera rechaza, el pedido se cae y el objeto vuelve a como estaba.
- **Entrega y confirmación** (RN-21, RN-22): con todas las aprobaciones, el objeto sigue a nombre de quien lo tiene hasta que quien lo recibe confirma que lo tiene. Recién entonces cambia de mano, queda "prestado" y se registra en la cadena de custodia.
- **Cancelar** (RN-23a): el dueño, quien tiene el objeto y quien lo pidió pueden cancelar el traspaso en cualquier etapa, y el objeto vuelve a su estado anterior, con quien lo tenía.
- **Máquina de estados explícita** en el dominio, para el pedido (pendiente → aprobado → completado, o rechazado o cancelado) y para el estado del objeto (disponible, prestado y en traspaso).
- **Cadena de custodia** (RN-22, RN-27, RN-28): cada entrega confirmada agrega un evento inmutable (de quién, a quién y cuándo), que la base no deja editar ni borrar. Quién tiene el objeto se deduce del último evento, o es el dueño si no hay ninguno. El cambio 6 suma la vista del dueño y el contador de días.
- **Quién lo tiene, a la vista** (RN-16): el listado del grupo, "Mis objetos" y la página del objeto muestran quién lo tiene ahora.
- **Cambia una regla del cambio 3:** eliminar un objeto pasa a ser un **borrado lógico**. El objeto desaparece de todos los listados y no se puede pedir, pero su cadena de custodia queda intacta.
- **Cambia una regla del cambio 2:** RN-08 deja de ser provisoria. No se puede salir de un grupo ni ser quitado teniendo objetos de otros, objetos propios fuera de las manos de uno, o participando de un traspaso en curso del grupo (como quien pide, quien tiene el objeto o su dueño).
- **Autorización por pedido:** el pedido lo ven solo quien lo pidió, quien tiene el objeto y su dueño (404 para los demás). Cada acción tiene a sus responsables (403 para los otros involucrados).
- **Frontend:** botón "Pedir prestado" en la página del objeto, una página "Pedidos" con los traspasos en curso del usuario y las acciones que puede hacer en cada uno, un enlace en el encabezado con cuántos esperan una respuesta suya, y quién tiene cada objeto en los listados.

## Capabilities

### New Capabilities

- `pedidos`: pedir un objeto, aprobar, rechazar, confirmar la entrega, cancelar, el listado de traspasos en curso del usuario y sus páginas del frontend.
- `cadena-de-custodia`: el registro inmutable de los cambios de mano y la regla de quién tiene el objeto.

### Modified Capabilities

- `objetos`: eliminar pasa a ser un borrado lógico; los listados y el detalle muestran quién tiene el objeto; mover y eliminar se protegen frente a un pedido simultáneo.
- `membresias`: RN-08 con su definición completa al quitar a un miembro y al salir de un grupo.
- `control-de-acceso`: se agrega la autorización por pedido (quién lo ve y quién hace cada acción).

## Impact

- **Backend:** dominio del pedido (con su máquina de estados), de las transiciones del objeto y de la cadena de custodia; sus casos de uso, puertos y adaptadores; la consulta real de RN-08 en lugar de `NoItemsYet`; la dependencia de autorización por pedido y los endpoints de `/api/items/{id}/transfers` y `/api/transfers`.
- **Base de datos:** migración con las tablas `transfers` y `custody_events` (con un trigger que impide editar o borrar eventos), y la columna `deleted_at` en `items`.
- **Frontend:** página `/pedidos`, el botón para pedir en `/objetos/[id]`, quién lo tiene en los listados, el enlace del encabezado y el cliente de la API regenerado.
- **Docs:** `brief.md` ya tiene las decisiones confirmadas; `CLAUDE.md` y un ADR nuevo sobre los bloqueos.
