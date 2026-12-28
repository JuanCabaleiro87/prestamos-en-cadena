# 0005. Autorización por recurso con dependencias, y 404 o 403 según la relación

- **Estado:** aceptada
- **Fecha:** 2026-12-26

## Contexto

No hay roles globales (RN-02): lo que un usuario puede hacer depende de su relación con cada recurso. Con los grupos aparecen dos relaciones, miembro y administrador, y después van a sumarse otras: dueño o tenedor de un objeto.

Hay que decidir dos cosas:

1. Dónde se verifica la relación, para que ningún endpoint se olvide de hacerlo.
2. Qué se le responde a quien no tiene permiso, sabiendo que la respuesta también puede contar algo, por ejemplo que un grupo existe.

## Decisión

- **La verificación es un caso de uso chico de `application/`**: `get_member_group` y `get_admin_group` reciben el id del grupo y el usuario. Devuelven el `Group` o lanzan un error de dominio. Se prueban con fakes, sin HTTP.
- **En la capa HTTP se envuelven como dependencias** que leen el id de la ruta: `MemberGroup = Annotated[Group, Depends(member_group)]` y `AdminGroup = Annotated[Group, Depends(admin_group)]`. Un endpoint de administración pide `group: AdminGroup` y recibe el grupo ya autorizado. Sin la dependencia no tiene el grupo, así que no se puede olvidar la verificación.
- **Quien no es miembro recibe 404**, el mismo error que para un grupo inexistente (`GroupNotFoundError`). Así nadie puede averiguar qué grupos existen probando ids.
- **El miembro común que intenta administrar recibe 403** (`NotGroupAdminError`). Ya sabe que el grupo existe, así que no hay nada que esconder, y el mensaje le explica por qué no puede.
- **Lo mismo vale para las invitaciones:** una invitación dirigida a otro usuario no existe para él (404).
- **Los casos de uso de escritura reciben el recurso ya autorizado** (`invite_user(group, ...)`, `remove_member(group, ...)`) y no repiten la búsqueda. El docstring de cada uno dice qué autorización supone.

## Alternativas consideradas

- **Verificar dentro de cada caso de uso de escritura.** Es más seguro si otro adaptador los llamara sin pasar por las dependencias, pero repite la búsqueda del grupo y de la membresía en cada uno. Por ahora el único adaptador de entrada es HTTP. Si apareciera otro (una CLI, una cola), sus puntos de entrada usarían los mismos `get_member_group` y `get_admin_group`.
- **Responder siempre 403.** Es más fácil de depurar, pero confirma que el id es un grupo real.
- **Responder siempre 404, también al miembro común.** Esconde algo que el miembro ya sabe, y el frontend no podría explicarle por qué no puede hacer lo que intentó.
- **Una librería de permisos o de políticas** (por ejemplo, Casbin). Para dos relaciones por recurso es más maquinaria que la regla escrita en Python, y no se integra con `Depends` ni con los tipos de pyright.

## Consecuencias

- Las próximas autorizaciones (`OwnedItem`, `HeldItem` en los cambios 3 y 4) siguen el mismo patrón: un caso de uso que verifica la relación y una dependencia `Annotated` que lo conecta.
- Hay tests en las dos capas. Los de los casos de uso cubren cada relación con fakes, y los de integración prueban las dependencias con rutas registradas solo para el test, además de cada endpoint real.
- Un 404 inesperado puede venir de un id equivocado o de falta de permiso. Los logs del request registran la ruta y el código, y los tests distinguen los dos casos.
