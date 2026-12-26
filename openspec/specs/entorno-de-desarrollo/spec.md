# entorno-de-desarrollo Specification

## Purpose

Define lo que un desarrollador o la integración continua pueden esperar del repositorio: levantar el entorno local, verificar la calidad del código desde la raíz y tener cada commit y cada push revisados automáticamente.

## Requirements

### Requirement: Instalación desde la raíz con lockfiles

El repositorio SHALL instalar las dependencias de los dos paquetes con un único comando ejecutado en la raíz. Cada paquete MUST versionar su lockfile, y la instalación de la CI MUST fallar si un lockfile no coincide con las dependencias declaradas.

#### Scenario: Instalación en un clon limpio

- **WHEN** un desarrollador clona el repo y ejecuta `just install` en la raíz
- **THEN** quedan instaladas las dependencias del backend y del frontend, incluida la versión de Python fijada por el proyecto, sin pasos manuales adicionales

#### Scenario: Lockfile desactualizado en CI

- **WHEN** la CI instala con los lockfiles congelados y las dependencias declaradas de un paquete no coinciden con su lockfile
- **THEN** la instalación falla y la CI se marca como fallida

### Requirement: Base de datos local con base separada para tests

El repositorio SHALL proveer un entorno de PostgreSQL que se levanta con un solo comando y que expone dos bases distintas: una para desarrollo y otra para tests.

#### Scenario: Levantar la base de datos

- **WHEN** un desarrollador copia `.env.example` a `.env` y ejecuta `docker compose up -d`
- **THEN** PostgreSQL queda disponible con la base de desarrollo y la base de tests creadas

#### Scenario: Aislamiento de los tests

- **WHEN** se ejecutan los tests que usan base de datos
- **THEN** se conectan a la base de tests y nunca a la de desarrollo

### Requirement: Variables de entorno documentadas

Toda variable de entorno que el proyecto lea SHALL figurar en un archivo `.env.example` versionado, con un valor de ejemplo válido para desarrollo local. Los archivos `.env` reales MUST NOT versionarse.

#### Scenario: Variable nueva sin documentar

- **WHEN** un cambio agrega una variable de entorno
- **THEN** el mismo cambio la agrega al `.env.example` correspondiente

#### Scenario: Archivo .env ignorado

- **WHEN** un desarrollador crea un `.env` y ejecuta `git status`
- **THEN** el archivo no aparece como cambio a versionar

### Requirement: Verificación de calidad desde la raíz

El repositorio SHALL exponer en la raíz comandos que ejecuten, sobre los dos paquetes, el chequeo de formato, el lint, el chequeo de tipos y los tests. Cada comando MUST terminar con error si falla en cualquiera de los paquetes.

#### Scenario: Todo en orden

- **WHEN** un desarrollador ejecuta `just check` sobre el repo sin errores
- **THEN** corren formato, lint, tipos y tests de los dos paquetes y el comando termina con código de salida 0

#### Scenario: Falla en un paquete

- **WHEN** el backend tiene un error de tipos y el frontend no tiene errores
- **THEN** `just typecheck` termina con código de salida distinto de 0

### Requirement: Revisión de cada commit con GGA

Cada commit SHALL pasar por un hook de pre-commit versionado que ejecuta GGA con las reglas de `AGENTS.md` y después el formato y el lint de los archivos staged. Si GGA no está disponible, el hook MUST fallar con un mensaje que explique cómo instalarlo o cómo omitirlo de forma explícita.

#### Scenario: Commit que respeta las reglas

- **WHEN** un desarrollador commitea archivos que cumplen las reglas de `AGENTS.md` y el formato
- **THEN** el commit se crea

#### Scenario: Commit que viola una regla

- **WHEN** un desarrollador commitea un archivo que viola una regla de `AGENTS.md`
- **THEN** el commit se rechaza y GGA indica la regla violada

#### Scenario: GGA no instalado

- **WHEN** un desarrollador commitea sin tener `gga` en el PATH
- **THEN** el commit se rechaza con un mensaje que explica cómo instalar GGA o cómo omitirlo con una variable de entorno explícita

### Requirement: Integración continua

La CI SHALL ejecutar, en cada push a `main` y en cada pull request hacia `main`, la instalación congelada, el formato, el lint, el chequeo de tipos y los tests de los dos paquetes, contra una base PostgreSQL real para los tests del backend. La rama `main` MUST aceptar cambios solo por pull request con la CI en verde.

#### Scenario: Pull request en verde

- **WHEN** se abre un pull request cuyo código pasa todas las verificaciones
- **THEN** la CI termina en verde y el pull request se puede mergear

#### Scenario: Pull request con un test fallando

- **WHEN** se abre un pull request con un test que falla
- **THEN** la CI termina en rojo y el pull request no se puede mergear

#### Scenario: Push directo a main

- **WHEN** alguien intenta pushear un commit directo a `main`
- **THEN** GitHub rechaza el push

### Requirement: Cliente de la API generado y al día

El frontend SHALL usar un cliente de la API generado desde la especificación OpenAPI del backend, sin tipos de la API escritos a mano. La especificación y el cliente generado MUST versionarse, regenerarse con un solo comando desde la raíz, y la CI MUST fallar si no coinciden con el código del backend.

#### Scenario: Regenerar sin cambios

- **WHEN** un desarrollador ejecuta `just api-generate` sin haber cambiado la API
- **THEN** no queda ninguna diferencia en los archivos versionados

#### Scenario: Endpoint cambiado sin regenerar

- **WHEN** se abre un pull request que cambia un endpoint del backend sin regenerar el cliente
- **THEN** la CI termina en rojo indicando que el cliente no está al día
