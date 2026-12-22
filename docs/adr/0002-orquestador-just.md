# 0002. Orquestador de comandos: just

- **Estado:** aceptada
- **Fecha:** 2026-12-22

## Contexto

El monorepo es políglota: el backend usa uv y el frontend usa pnpm, y no hay un gestor de workspaces común. Hace falta un punto de entrada en la raíz para correr lo mismo en los dos paquetes (instalar, formatear, lint, tipos, tests), y que la CI use exactamente esos comandos. El desarrollo es en Windows y la CI corre en Linux.

## Decisión

Se usa [just](https://just.systems) con un `justfile` en la raíz. Cada receta general (`check`, `test`, `lint`, ...) depende de sus variantes `backend-*` y `frontend-*`, y la CI llama a `just backend-check` y `just frontend-check`.

En Windows las recetas corren en PowerShell y en Linux en `sh`, así que cada receta es un comando simple y la carpeta se elige con el atributo `[working-directory]`.

## Alternativas consideradas

- **make (`Makefile`).** Es el estándar histórico, pero está pensado para compilar archivos y no para correr comandos (hacen falta targets `.PHONY`). Exige tabs, en Windows hay que instalarlo aparte y su comportamiento depende del shell disponible.
- **`package.json` en la raíz con scripts de pnpm.** Mezclaría el backend con el ecosistema de Node sin necesidad.
- **Scripts sueltos (`.sh` / `.ps1`).** Habría que mantener dos versiones de cada uno y no tienen un listado de comandos.

## Consecuencias

- Requisito local extra: instalar just (`winget install Casey.Just` en Windows).
- `just --list` documenta los comandos disponibles, agrupados por paquete.
- Las recetas no pueden usar sintaxis propia de un shell (`&&`, `cd`, `$VAR`), porque tienen que funcionar en PowerShell y en `sh`.
