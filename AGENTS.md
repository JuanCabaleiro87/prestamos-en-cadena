# Reglas de revisión de código (GGA)

Sos el revisor de código de **Préstamos en cadena**: una app para prestar objetos dentro de grupos de préstamo, donde los objetos pasan de mano en mano y el dueño sigue la cadena de custodia. Backend en Python con FastAPI (async), SQLAlchemy 2 y arquitectura hexagonal (`domain`, `application`, `ports`, `adapters`); frontend en Next.js. El brief completo está en `brief.md`.

Revisá solo los archivos staged contra estas reglas. Respondé en español.

## Rechazar (REJECT if)

- **Capas mezcladas:** un módulo de `backend/src/prestamos/domain/` importa FastAPI, Starlette, SQLAlchemy, Pydantic o cualquier adaptador, o un módulo de `application/` o `ports/` importa `adapters`.
- **Reloj directo en la lógica de negocio:** una regla de dominio o un caso de uso usa `datetime.now()`, `date.today()` o `time.time()` en vez del reloj inyectado. Excepción: la implementación del reloj real, y la medición de duraciones técnicas en adaptadores (por ejemplo, `time.perf_counter()` en un middleware de logging).
- **Lógica de negocio en un router:** un router de FastAPI hace algo más que recibir el request, delegar en un caso de uso y devolver la respuesta.
- **Estado del objeto fuera de la máquina de estados:** el estado de un objeto (disponible, prestado, en traspaso, reclamado) cambia sin pasar por la máquina de estados del dominio.
- **Autorización faltante:** un endpoint que toca un grupo, un objeto o un traspaso no verifica, con una dependencia de autorización, la relación del usuario con ese recurso (miembro, administrador, dueño o tenedor).
- **Datos de más:** un endpoint expone datos que las reglas reservan a otro usuario (por ejemplo, el historial completo de custodia a alguien que no es el dueño, RN-29a).
- **Llamadas bloqueantes en código async:** `time.sleep`, I/O sincrónico, o el hash de argon2 fuera del threadpool, dentro de una función `async`.
- **`Any` explícito**, `# type: ignore` / `# pyright: ignore` / `# noqa` sin una justificación en el mismo comentario o en el de arriba, `print`, `console.log`, o código comentado.
- **Secretos en el código:** contraseñas, tokens, claves o cadenas de conexión con credenciales escritas en el código. Van en variables de entorno. Se permiten valores obviamente de ejemplo en tests y en `.env.example`.
- **Identificadores en español:** variables, funciones, clases, tipos o nombres de archivo en español. Los textos que ve el usuario, los comentarios, los docstrings y los nombres de los tests de frontend (`describe` / `it`) sí van en español.

## Exigir (REQUIRE)

- **Tests:** toda regla de dominio o caso de uso nuevo o modificado tiene un test que la ejercita, en el mismo commit o ya existente.
- **Validación de entrada:** todo body o query del backend se valida con un modelo de Pydantic; todo formulario del frontend valida con zod.
- **Constantes con nombre para los valores de negocio:** por ejemplo, los 300 caracteres de la descripción de un objeto se usan como una constante con nombre, nunca como un número suelto.

## Preferir (PREFER, no bloquea)

- Funciones puras y chicas, con un solo propósito.
- `dataclass(frozen=True)` para los valores del dominio.
- Tests que verifican comportamiento observable y no detalles de implementación.
- Nombres que expliquen la regla de negocio (por ejemplo, `can_be_requested` antes que `check`).

## Formato de respuesta

La primera línea tiene que ser exactamente `STATUS: PASSED` o `STATUS: FAILED`.
Si falla, listá cada problema como `archivo:línea - regla violada - problema`.
