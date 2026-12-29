# Préstamos en cadena — Brief del proyecto

> Fuente de verdad del proyecto. Las reglas numeradas (RN-xx) están confirmadas.
> Lo marcado como **[SUPUESTO]** es una propuesta que **no se implementa sin confirmarla** con Juan antes de escribir la spec correspondiente.

## 1. Qué es

Una app para prestar cosas (libros, juegos, herramientas) dentro de **grupos de préstamo**. Los objetos pueden pasar de mano en mano sin volver al dueño, y el dueño siempre sabe dónde está cada uno, quién lo tiene y hace cuánto, gracias a la **cadena de custodia**.

**Objetivo del proyecto:** proyecto de portfolio para mostrar desarrollo full stack asistido por IA (Claude Code) con un stack nuevo para el autor (Python + FastAPI), arquitectura explícita, SDD con OpenSpec y TDD.

**Tono:** se permiten detalles de humor en los textos de la interfaz para descontracturar (por ejemplo: *"Mati lleva 47 días con tu taladro"*).

---

## 2. Reglas de negocio

### 2.1 Usuarios y autenticación
- **RN-01** Registro e inicio de sesión solo con nombre de usuario y contraseña (sin validación de mail en el MVP).
- **RN-02** No hay roles globales. Los permisos dependen de la relación del usuario con cada grupo y con cada objeto (autorización por recurso).

### 2.2 Grupos de préstamo
- **RN-03** Cualquier usuario puede crear todos los grupos que quiera. Quien crea un grupo es su **administrador**.
- **RN-04** Un usuario puede ser administrador de unos grupos y miembro común de otros al mismo tiempo.
- **RN-05** El administrador solo puede agregar y quitar miembros. No puede editar ni gestionar los objetos de otros.
- **RN-06** Para agregar a alguien, el administrador busca usuarios y le envía una **invitación**. El invitado puede **aceptarla o rechazarla**, y solo pasa a ser miembro si acepta.
- **RN-07** Un miembro puede **salir del grupo** cuando quiera, con la misma restricción de RN-08.
- **RN-08** No se puede quitar a un miembro (ni puede salir por su cuenta) mientras **tenga en su poder objetos de otros** o **tenga objetos propios prestados** dentro de ese grupo. Primero se tiene que devolver todo.
  - (confirmado) También cuenta participar de un **traspaso en curso** del grupo (como quien pide, quien tiene el objeto o su dueño): primero se cancela o se completa.
- **RN-08a** El administrador no puede salir de su propio grupo (sin traspaso de administración en el MVP).

### 2.3 Objetos
- **RN-09** Cada objeto tiene un único dueño, que es el único que puede crearlo, editarlo y eliminarlo.
- **RN-10** Un objeto pertenece a **un solo grupo a la vez**. El dueño decide en qué grupo está, lo cambia o lo quita, y tiene que ser miembro de ese grupo.
- **RN-11** El objeto solo se puede **eliminar, cambiar de grupo o quitar del grupo** cuando está en poder de su dueño.
- **RN-12** Campos del objeto: nombre, descripción, categoría, imagen (URL) y **`consultar`** (booleano).
- **RN-13** Si `consultar` es verdadero, cada préstamo o traspaso del objeto necesita la **aprobación del dueño**.
- **S-02** (confirmado) `consultar` es verdadero por defecto.
- **S-03** (confirmado) Las categorías salen de una tabla cargada por seed con un listado fijo: Libros, Juegos de mesa, Videojuegos, Películas y series, Música, Herramientas, Electrónica, Cocina, Deportes, Camping y viajes, Ropa y disfraces, y Otra.
- **S-04** (confirmado) Un objeto puede no estar en ningún grupo. En ese caso solo lo ve su dueño. Cuando el dueño sale de un grupo o lo quitan, sus objetos de ese grupo quedan sin grupo.
- **S-05** (confirmado) Límite de caracteres de la descripción: 300, igual que en el proyecto anterior. El nombre es obligatorio, de 2 a 60 caracteres; la categoría es obligatoria, y la imagen es opcional (una URL http o https de hasta 500 caracteres).

### 2.4 Estados del objeto
- **RN-14** Estados posibles:
  - **Disponible:** lo tiene el dueño.
  - **Prestado:** lo tiene otro miembro.
  - **En traspaso:** tiene un pedido o una entrega en curso, desde que alguien lo pide hasta que quien lo recibe confirma que lo tiene (o hasta que se cancela).
- **RN-15** Además del estado, un objeto puede estar marcado como **reclamado** (ver RN-24).

### 2.5 Listado del grupo y pedidos
- **RN-16** Cada miembro ve el listado de objetos del grupo, incluidos los prestados, con quién los tiene en ese momento.
- **RN-17** Solo los miembros del grupo al que pertenece un objeto pueden pedirlo prestado.
- **RN-18** Un objeto **en traspaso** o **reclamado** no se puede pedir.
- **RN-19** El pedido le llega a **quien tiene el objeto en ese momento**, sea el dueño o no (préstamo inicial y traspaso en cadena siguen el mismo flujo). Quien lo tiene acepta o rechaza el pedido.
- **RN-19a** **Al pedirse, el objeto pasa a en traspaso.** Por eso hay **un solo pedido activo por objeto**: si otra persona intenta pedirlo, recibe un aviso de que ya fue pedido. Si dos pedidos llegan al mismo tiempo, solo uno prospera.
  - *Decisión a revisar después de probarla en uso; si no resulta práctica, se reemplaza por permitir varios pedidos pendientes.*
- **RN-20** Si quien tiene el objeto no es el dueño y `consultar` es verdadero, el pedido también necesita la **aprobación del dueño**. Si el dueño lo rechaza, el objeto sigue con quien lo tiene.
  - Cuando el dueño tiene el objeto, al aceptar el pedido ya lo está aprobando.
- **RN-20a** Cuando hacen falta la aprobación del dueño y la de quien tiene el objeto, se piden **en paralelo** (a los dos les llega a la vez) y el pedido avanza cuando aceptaron los dos, en cualquier orden. Si cualquiera rechaza, el pedido se cae.
- **S-09** (confirmado) No se puede pedir un objeto que uno mismo tiene, ni uno propio (para recuperarlo existe reclamar).

### 2.6 Entrega y confirmación
- **RN-21** Mientras está en traspaso, el objeto sigue registrado a nombre de quien lo tiene. Cuando se reunieron todas las aprobaciones necesarias, se hace la entrega física.
- **RN-22** El cambio de mano se hace efectivo **recién cuando quien recibe confirma** que tiene el objeto. Recién entonces se registra en la cadena de custodia. Esta regla vale para toda entrega, devoluciones incluidas.
- **RN-23** El dueño recibe una notificación cada vez que su objeto cambia de manos, haya tenido que aprobarlo o no.
- **RN-23a** Mientras el objeto está en traspaso, pueden **cancelar el traspaso** el dueño, quien tiene el objeto y quien lo va a recibir, en cualquier etapa (antes o después de las aprobaciones, y también si quien recibe no lo recibió). Al cancelarse, el objeto vuelve al estado anterior, con quien lo tenía, y se avisa a los demás involucrados.

### 2.7 Devolución y reclamo
- **RN-24** **Reclamar:** el dueño puede reclamar su objeto cuando quiera, lo tenga quien lo tenga. Quien lo tiene recibe una notificación y el objeto queda marcado como reclamado. Un objeto reclamado no se puede pasar a nadie más y solo se puede devolver.
- **RN-24a** El reclamo **cancela cualquier traspaso en curso** del objeto: el objeto se queda con quien lo tenía, queda marcado como reclamado y se avisa a todos los involucrados (por ejemplo, a quien lo había pedido).
- **RN-24b** Antes de reclamar, la app le muestra al dueño un **aviso de confirmación**: se va a cancelar cualquier traspaso en curso y el objeto queda en estado reclamado hasta que él confirme que lo recibió. El reclamo se concreta solo si el dueño confirma.
- **S-16** (confirmado) No se puede reclamar un objeto que ya está en camino de vuelta al dueño (devolución en curso), porque no tendría efecto.
- **RN-25** **Devolver:** quien tiene un objeto puede devolverlo **directamente al dueño** en cualquier momento, sin importar por cuántas manos haya pasado.
  - (confirmado) Si el objeto tiene un pedido en curso, la devolución lo cancela (como el reclamo). La devolución la inicia siempre quien tiene el objeto: el dueño no puede registrarla por su cuenta.
- **RN-26** La devolución sigue la regla de RN-22: el objeto queda en traspaso hasta que el **dueño confirma que lo recibió**. Recién entonces vuelve a **disponible** y se quita la marca de reclamado.

### 2.8 Cadena de custodia
- **RN-27** Cada objeto tiene un historial de cambios de mano: quién lo tuvo, desde cuándo y hasta cuándo.
- **RN-28** El historial es **inmutable**: los eventos nunca se editan ni se borran, y quién tiene el objeto ahora se deduce de ese historial.
  - (confirmado) La cadena nace en el cambio 4: cada entrega confirmada agrega un evento. Por eso eliminar un objeto es un **borrado lógico**: desaparece de los listados y no se puede pedir, pero su historial queda intacto. El cambio 6 suma la vista del dueño y el contador de días.
- **RN-29** El dueño ve la cadena completa de sus objetos y un **contador de días** con quien lo tiene ahora.
  - (confirmado) La cadena incluye los tramos en que lo tuvo el dueño, desde que creó el objeto. Los días son días corridos de 24 h desde la entrega confirmada. El contador aparece en la página del objeto y en "Mis objetos".
- **RN-29a** Los miembros del grupo ven quién tiene el objeto ahora (RN-16), pero el historial completo lo ve **solo el dueño**.

### 2.9 Notificaciones
- **RN-30** Las notificaciones son **solo dentro de la app** (sin mail ni push).
- **[SUPUESTO] S-12** Eventos que generan notificación: invitación recibida, invitación aceptada o rechazada, pedido recibido, aprobación pedida al dueño, pedido aceptado o rechazado, traspaso cancelado (incluido por reclamo), entrega pendiente de confirmar, cambio de mano confirmado (al dueño), reclamo recibido, devolución confirmada y miembro que sale del grupo (al administrador).
- **[SUPUESTO] S-13** Las notificaciones se pueden marcar como leídas. Se consultan por polling, sin tiempo real en el MVP.

---

## 3. Fuera del MVP (a propósito)

- Plazos de devolución y recordatorios automáticos.
- Eliminación de grupos.
- Devolución automática de objetos al quitar a un miembro (o cuando sale).
- Traspaso de la administración de un grupo.
- Lista de espera para objetos muy pedidos.
- Reputación de usuarios.
- Reportar objetos perdidos.
- Subida de imágenes (en el MVP solo URL).
- Notificaciones por mail, push o en tiempo real.
- Validación de mail y recuperación de contraseña.

---

## 4. Stack técnico

### 4.1 Estructura
- Monorepo **políglota** con `backend/` y `frontend/`.
- El frontend usa **pnpm**, el backend **uv**, y la orquestación de comandos en la raíz se hace con un `justfile` ([just](https://just.systems), decisión en un ADR).

### 4.2 Backend
| Pieza | Elección |
|---|---|
| Lenguaje | Python, última versión estable (verificar al arrancar) |
| Gestor de paquetes | uv |
| Framework | FastAPI, **async** |
| ORM y migraciones | SQLAlchemy 2.0 (async, con asyncpg) + Alembic |
| Validación y configuración | Pydantic v2 + pydantic-settings |
| Autenticación | JWT (PyJWT) en cookie httpOnly; hash de contraseñas con argon2, ejecutado en un threadpool para no bloquear el event loop |
| Autorización | Dependencias de FastAPI (`Depends`) por relación con el recurso (miembro, administrador del grupo, dueño o tenedor del objeto) |
| API | OpenAPI generado automáticamente por FastAPI |
| Seguridad | Rate limiting (con `limits`, como dependencias de FastAPI) y middleware de headers de seguridad |
| Reloj | Inyectable con `Depends` y reemplazable en tests con `dependency_overrides` (lo usan el contador de días y los timestamps de la cadena) |
| Tests | pytest (+ pytest-asyncio), httpx, Faker / factory_boy, y e2e contra una base real |
| Calidad | Ruff (lint y formato) + pyright (decisión en un ADR) |
| Observabilidad | Logging estructurado y endpoint de health check |

### 4.3 Arquitectura del backend
- **Arquitectura hexagonal / clean:**
  - **Dominio:** entidades y reglas de negocio puras, sin importar FastAPI ni SQLAlchemy.
  - **Casos de uso / aplicación:** orquestan el dominio.
  - **Puertos:** interfaces de repositorios.
  - **Adaptadores:** SQLAlchemy y la API HTTP con FastAPI.
- Las reglas de RN-08, RN-11, RN-18 a RN-22 y RN-24 a RN-26 viven en el dominio y se testean de forma aislada, sin base de datos.
- Las transiciones de estado del objeto se modelan como una **máquina de estados** explícita.
- **Concurrencia:** los pedidos, aprobaciones, cancelaciones y reclamos sobre un mismo objeto se protegen con transacciones y bloqueos en Postgres. Por ejemplo, si dos personas piden el mismo objeto al mismo tiempo, solo uno de los pedidos lo pasa a en traspaso (RN-19a), y un reclamo simultáneo a una confirmación deja el objeto en un estado válido.

### 4.4 Frontend (igual que en Puntajes con criterio)
- Next.js con App Router, TypeScript y React Compiler.
- Tailwind CSS + shadcn/ui sobre Base UI.
- TanStack Query para los datos del servidor.
- React Hook Form + zod para los formularios.
- Cliente de la API generado desde el OpenAPI del backend con `openapi-typescript` + `openapi-fetch`, sin tipos escritos a mano.
- Protección de rutas con el middleware de Next.
- Tests con Vitest + Testing Library + MSW, más **Playwright para e2e reales** de los flujos principales (y para las capturas del README).

### 4.5 Base de datos e infraestructura
- PostgreSQL.
- Docker Compose para el entorno local, con bases separadas para desarrollo y tests.
- CI con GitHub Actions: lint, tipos y tests de los dos lados, y verificación de que el cliente generado esté al día.
- **Deploy:** fuera del MVP por ahora, igual que en Puntajes con criterio. Si más adelante hace falta una demo online, se decide la plataforma en un ADR (S-14 queda en suspenso).

---

## 5. Metodología

- **SDD con OpenSpec:** cada funcionalidad es un cambio con propuesta, specs (requisitos con escenarios), diseño y tareas. Al terminar se archiva y sus specs pasan a ser la documentación viva.
- **TDD visible en el historial:** cada tarea con commit en rojo, después verde y, cuando haga falta, refactor.
- **ADRs** en `docs/adr/`, uno por decisión de arquitectura importante. El primero es "backend async".
- **Revisión con GGA** (hook de pre-commit con las reglas de `AGENTS.md`).
- **GitHub Flow:** `main` protegida, ramas `cambio/<nombre>`, PR con la CI en verde y merges sin squash.
- **Issues + GitHub Project** (Por hacer / En curso / Hecho). La fase 2 se registra con la etiqueta `fase-2`.
- **Desarrollo con Claude Code:** antes de cada spec se repasan con Juan las reglas involucradas y los supuestos pendientes. Nada marcado como supuesto se implementa sin confirmarlo.

### Orden de cambios (S-15, confirmado)
0. **Base del repo:** estructura del monorepo, lint, hooks, CI, Docker, health check y primeros ADRs.
1. **Autenticación:** registro, login y sesión.
2. **Grupos y membresías:** crear grupos, invitaciones, aceptar o rechazar, quitar miembros y salir.
3. **Objetos:** ABM, categorías, asignación de grupo y `consultar`.
4. **Pedidos y préstamos:** pedir, aprobar y aceptar, entrega y confirmación, traspaso en cadena.
5. **Devolución y reclamo.**
6. **Cadena de custodia y contador de días.**
7. **Notificaciones.**

---

## 6. Cuidados de entorno (Windows)
- Política de ejecución de PowerShell para `pnpm`.
- Docker Desktop instalado en la carpeta del usuario.
- No usar `Set-Content` para editar archivos, porque rompe los acentos.
