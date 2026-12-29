# 0006. Concurrencia con bloqueos de fila en Postgres, con la fila del objeto como punto de orden

- **Estado:** aceptada
- **Fecha:** 2026-12-29

## Contexto

Con los pedidos aparecen operaciones que compiten por un mismo objeto: dos personas que lo piden a la vez (RN-19a), un traspaso que se cancela mientras quien lo recibe confirma (RN-23a y RN-22), un dueño que lo elimina o lo cambia de grupo mientras alguien lo pide (RN-11), y un miembro que sale del grupo mientras le piden uno de sus objetos (RN-08). El brief pide que la concurrencia la resuelva Postgres (sección 4.3).

Verificar en Python y después escribir no alcanza: entre la lectura y la escritura puede colarse otro request (*check-then-act*). Hace falta que la base ordene las operaciones.

## Decisión

- **La fila del objeto es el punto de serialización.** Toda operación que cambia un objeto o su pedido empieza con `SELECT ... FOR UPDATE` sobre esa fila (`ItemRepository.get_for_update`) y recién después lee el pedido (`TransferRepository.get_for_update`). La segunda operación espera a que termine la primera, relee el estado y recibe el 409 que corresponda.
- **Siempre se bloquea en el mismo orden**: primero el objeto, después el pedido. Así dos operaciones no pueden esperarse en círculo (deadlock).
- **Los casos de uso deciden el orden; los repositorios, cómo se bloquea.** El caso de uso pide `get_for_update` y el adaptador usa `with_for_update()` con `populate_existing=True`, para que la sesión relea la fila aunque ya la tenga en memoria.
- **Eliminar y mover un objeto lo releen con el lock** antes de aplicar RN-11, aunque la dependencia `OwnedItem` ya lo haya leído. Pedir tampoco usa `VisibleItem`: el caso de uso bloquea el objeto y verifica la visibilidad sobre la versión bloqueada.
- **Reclamar y devolver bloquean el objeto y después su traspaso en curso** (`TransferRepository.get_active_for_item_for_update`), con el mismo orden. Así un reclamo y una confirmación simultáneos se ordenan (o el reclamo cancela el pedido, o el objeto cambia de mano y queda reclamado con quien lo recibió), y un reclamo y una devolución también (si gana la devolución, el reclamo recibe 409 por S-16).
- **Salir del grupo bloquea la membresía** (`FOR UPDATE`) y los objetos propios del miembro en ese grupo antes de verificar RN-08. **Pedir bloquea la membresía de quien pide en modo compartido** (`FOR SHARE`): varios pedidos pueden leerla a la vez, pero nadie la borra hasta que terminen.
- **Como respaldo, un índice único parcial** en `transfers(item_id) WHERE status IN ('pending', 'approved')` hace imposible un segundo pedido en curso, aunque algún camino futuro se olvide del lock. Es el mismo patrón de las invitaciones (ADR 0005).

## Alternativas consideradas

- **Solo el índice único parcial.** Resuelve los dos pedidos simultáneos, pero no las demás carreras: cancelar y confirmar a la vez no insertan filas nuevas.
- **Bloqueo optimista con una columna de versión.** Evita esperas, pero cada conflicto vuelve como error y el cliente tiene que reintentar. Con transacciones de un request y pocas operaciones simultáneas por objeto, esperar el lock es más simple y da respuestas más claras (un 409 con el motivo real).
- **Aislamiento `SERIALIZABLE`.** Postgres detecta las carreras solo, pero aborta transacciones que hay que reintentar, y el comportamiento depende de todo lo que lee cada una. Los locks explícitos dejan escrito qué se protege y por qué.
- **Locks de aplicación (por ejemplo, `asyncio.Lock` por objeto).** No sirven con más de un proceso de Uvicorn ni con más de una instancia.

## Consecuencias

- Un request que espera un lock ocupa una conexión del pool mientras tanto. Las transacciones son cortas y no hacen llamadas externas, así que alcanza el pool por defecto.
- Los tests de concurrencia (`tests/integration/test_transfer_concurrency.py` y `test_return_concurrency.py`) lanzan las dos operaciones con `asyncio.gather` y aceptan los dos órdenes posibles. Sin los locks de la membresía, el test de pedir y salir del grupo a la vez falló: los dos requests prosperaban.
- Los fakes de `tests/fakes.py` registran qué se bloqueó y en qué orden, así los tests de los casos de uso verifican que se piden los locks sin necesitar una base.
- El cambio 5 (devolución y reclamo) siguió el mismo orden sin locks nuevos: la devolución es un traspaso más, así que el índice único parcial también impide dos devoluciones en curso, y el reclamo cancela el pedido en curso dentro del mismo lock (RN-24a).
