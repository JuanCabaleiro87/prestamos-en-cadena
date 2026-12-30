# Design

## Context

La cadena de custodia existe desde el cambio 4: `custody_events` guarda cada entrega confirmada (devoluciones incluidas), un trigger la vuelve inmutable, y `holder_id_column()` deduce quién tiene cada objeto del último evento. El puerto `CustodyRepository` solo sabe agregar. `ItemResponse` ya recibe a quien pregunta para calcular `actions`, y el reloj es inyectable (`AppClock`, `FixedClock` en los tests).

## Goals / Non-Goals

**Goals:**

- Armar los tramos y contar los días en el dominio, como funciones puras probadas sin base.
- Que la cadena y el contador los vea solo el dueño (RN-29a), con la misma regla de 403 y 404 del ADR 0005.
- Que el contador del listado no sume una consulta por objeto.

**Non-Goals:**

- Mostrar los traspasos rechazados o cancelados: no dejan rastro en la cadena (RN-22).
- Notificaciones de cambio de mano (cambio 7).
- Paginar la cadena: un objeto tiene pocos eventos.

## Decisions

### 1. Los tramos se arman en el dominio

`custody_chain(owner_id, created_at, events)` en `domain/custody.py` recibe los eventos en orden y devuelve `CustodyStretch(holder_id, since, until)`, del más reciente al más viejo. El primer tramo es del dueño, desde `created_at` hasta el primer evento; cada evento abre un tramo nuevo, de `to_user_id`, y cierra el anterior. El último queda con `until = None`.

No se guarda nada nuevo: los tramos se deducen de los eventos, como `holder_id` (RN-28).

### 2. Días completos de 24 h

`days_between(since, until)` devuelve `(until - since) // timedelta(days=1)`. Para el tramo actual, `until` es `clock.now()`. Es independiente de zonas horarias y se prueba con `FixedClock`. Los días se calculan en el backend y la API los entrega listos, así el frontend no depende del reloj del navegador.

### 3. Puerto y caso de uso

- `CustodyRepository.list_for_item(item_id)` devuelve los eventos del objeto en orden (`occurred_at`, `id`), con el nombre de quien lo recibió (`CustodyEntry`), en una sola consulta con join a `users`.
- `view_custody_chain(item, *, custody, clock)` en `application/custody.py` arma los tramos y los días. El nombre del dueño sale del `ItemView` que ya se lee para la respuesta.

### 4. Endpoint con `OwnedItem`

`GET /api/items/{id}/custody` recibe `item: OwnedItem`, así a un miembro del grupo (también al administrador) le responde 403 y a quien no ve el objeto, 404 (ADR 0005). La respuesta es una lista de tramos con `holder` (id y nombre), `since`, `until` (`null` en el actual) y `days`.

### 5. Contador en `ItemResponse`

El objeto suma un dato derivado, `Item.held_since`: la fecha del último evento, o `created_at` si no hay ninguno. El repositorio lo calcula en la misma consulta que `holder_id` (`held_since_column()`). `ItemResponse.held_days` es `null` salvo que quien pregunta sea el dueño y el objeto no esté en sus manos. Para calcularlo, los endpoints de objetos reciben el reloj (`AppClock`) y `from_view` recibe `now`.

*Alternativa descartada:* devolver `held_since` y contar en el frontend. Duplica la regla y la ata al reloj del navegador, que en los tests no se controla con `dependency_overrides`.

### 6. Frontend

- Una sección "Historial" en la página del objeto, solo para el dueño, con un tramo por fila: la persona ("vos" si es el dueño), las fechas (`Intl.DateTimeFormat('es-AR')`) y los días. El actual se marca "lo tiene ahora".
- El contador, en la página del objeto y en "Mis objetos": "mati lo tiene desde hoy", "mati lleva 1 día con tu Taladro", "mati lleva 47 días con tu Taladro". A partir de 60 días suma un remate ("¿Lo estará cuidando o ya lo adoptó?").

## Risks / Trade-offs

- **Un dato derivado más por objeto (`held_since`)** → es otra subconsulta sobre el índice `(item_id, occurred_at)`, en la misma consulta del listado.
- **`ItemResponse` depende del reloj** → los endpoints reciben `AppClock`, ya reemplazable en los tests; las respuestas que no son del dueño no cambian.
- **El nombre del objeto en el contador va tal cual** ("tu Taladro") → pasarlo a minúscula rompería los nombres propios ("tu Catán").
