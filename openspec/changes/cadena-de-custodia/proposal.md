# Proposal

## Why

Desde el cambio 4 cada entrega confirmada queda en la cadena de custodia, pero nadie la puede ver: el dueño no sabe por qué manos pasó su objeto ni hace cuánto lo tiene quien lo tiene. Este cambio muestra la cadena completa al dueño, con un contador de días ("Mati lleva 47 días con tu taladro"). Cubre RN-27, RN-29 y RN-29a, con las tres decisiones de RN-29 ya anotadas en el brief.

## What Changes

- **La cadena del dueño** (RN-27, RN-29): una línea de tiempo del objeto, de la más reciente a la más vieja, con un tramo por cada persona que lo tuvo: quién, desde cuándo, hasta cuándo y cuántos días. Incluye los tramos en que lo tuvo el dueño, empezando por la creación del objeto. El tramo actual no tiene fin.
- **Contador de días** (RN-29): cuántos días completos de 24 h lleva con el objeto quien lo tiene ahora, contados desde la entrega confirmada y calculados con el reloj inyectable. Lo ve solo el dueño, en la página del objeto y en "Mis objetos", y solo cuando el objeto no está en sus manos.
- **Solo el dueño** (RN-29a): la cadena es una ruta propia que responde 403 a los miembros del grupo, incluido el administrador, y 404 a quien no ve el objeto. Los miembros siguen viendo solo quién lo tiene ahora (RN-16).
- **Frontend:** una sección "Historial" en la página del objeto, solo para el dueño, y el contador con humor en la página del objeto y en las tarjetas de "Mis objetos".

## Capabilities

### New Capabilities

Ninguna.

### Modified Capabilities

- `cadena-de-custodia`: la vista de la cadena para el dueño, los tramos y el contador de días.
- `objetos`: el detalle y "Mis objetos" suman el contador de días para el dueño.
- `control-de-acceso`: la cadena de un objeto está reservada a su dueño.

## Impact

- **Backend:** los tramos y el cálculo de días en `domain/custody.py`, `list_for_item` en el puerto y el repositorio de la cadena, desde cuándo lo tiene quien lo tiene como dato derivado del objeto, el caso de uso y el endpoint `GET /api/items/{id}/custody`, y el contador en `ItemResponse`.
- **Base de datos:** sin migración: todo sale de `custody_events` y de `items.created_at`.
- **Frontend:** la sección "Historial" y el contador en la página del objeto, el contador en "Mis objetos" y el cliente de la API regenerado.
- **Docs:** `brief.md` ya tiene las decisiones; se actualiza `CLAUDE.md`.
