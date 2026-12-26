# Proposal

## Why

En esta app todo pasa dentro de los grupos de préstamo: los objetos se publican en un grupo y solo sus miembros pueden pedirlos. Antes de los objetos (cambio 3) hacen falta los grupos y la forma de entrar y salir de ellos. Este cambio cubre RN-03 a RN-08a, y escribe las primeras reglas de autorización por recurso de RN-02: qué puede hacer cada usuario según sea miembro o administrador de cada grupo.

## What Changes

- Crear grupos con nombre (3 a 50 caracteres) y descripción opcional (hasta 300). Quien lo crea queda como administrador y como su primer miembro. Los nombres se pueden repetir entre grupos. El administrador puede editar el nombre y la descripción.
- Listar los grupos del usuario, indicando en cuáles es administrador, y ver el detalle de un grupo con sus miembros. Solo los miembros ven un grupo: para los demás no existe (404).
- Buscar a quién invitar: el administrador escribe al menos 2 caracteres y ve hasta 10 usuarios cuyo nombre los contiene. No aparecen él, los miembros ni quienes ya tienen una invitación pendiente.
- Invitaciones (RN-06): como mucho una pendiente por usuario y grupo. El administrador la puede cancelar mientras está pendiente, y el invitado la acepta (y pasa a ser miembro) o la rechaza. No vencen. Si el invitado rechaza, sale o lo quitan, se lo puede volver a invitar.
- Una página de invitaciones recibidas, con aceptar y rechazar. Las notificaciones llegan en el cambio 7.
- Quitar miembros (administrador) y salir del grupo (miembro), con las restricciones de RN-08 y RN-08a. El administrador no puede salir de su grupo ni quitarse a sí mismo.
- La regla de RN-08 (no salir ni ser quitado con objetos de otros en su poder u objetos propios prestados) queda en el dominio desde ahora, con sus tests. La consulta de objetos llega por un puerto que por ahora responde que no hay ninguno, y el cambio 4 le pone la consulta real.
- Autorización por recurso con dependencias de FastAPI: "es miembro de este grupo" y "es administrador de este grupo".
- Frontend: la página inicial lista los grupos, una página para crear grupos, la página de cada grupo (con miembros, invitar, invitaciones pendientes, quitar y salir según el rol) y la página de invitaciones.

## Capabilities

### New Capabilities

- `grupos`: crear, listar, ver y editar grupos, y las páginas correspondientes del frontend.
- `membresias`: búsqueda de usuarios para invitar, invitaciones (enviar, cancelar, aceptar y rechazar), quitar miembros, salir del grupo y la regla de RN-08.

### Modified Capabilities

- `control-de-acceso`: se agrega la autorización por grupo (qué ven y qué pueden hacer quienes no son miembros, los miembros y el administrador).

## Impact

- **Backend:** dominio de grupos, membresías e invitaciones (con la máquina de estados de la invitación), sus casos de uso, puertos y adaptadores, las dependencias de autorización y los endpoints de `/api/groups` y `/api/invitations`.
- **Base de datos:** migración con las tablas `groups`, `memberships` e `invitations`, con un índice único parcial que impide dos invitaciones pendientes para el mismo usuario y grupo.
- **Frontend:** páginas `/`, `/grupos/nuevo`, `/grupos/[id]` e `/invitaciones`, un enlace a las invitaciones en el encabezado y el cliente de la API regenerado.
- **Docs:** ADR 0005 sobre la autorización por recurso con dependencias (y cuándo responder 404 o 403). `CLAUDE.md` se actualiza.
