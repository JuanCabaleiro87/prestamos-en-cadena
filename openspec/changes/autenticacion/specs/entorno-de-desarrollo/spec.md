# Spec Delta

## ADDED Requirements

### Requirement: Cliente de la API generado y al día

El frontend SHALL usar un cliente de la API generado desde la especificación OpenAPI del backend, sin tipos de la API escritos a mano. La especificación y el cliente generado MUST versionarse, regenerarse con un solo comando desde la raíz, y la CI MUST fallar si no coinciden con el código del backend.

#### Scenario: Regenerar sin cambios

- **WHEN** un desarrollador ejecuta `just api-generate` sin haber cambiado la API
- **THEN** no queda ninguna diferencia en los archivos versionados

#### Scenario: Endpoint cambiado sin regenerar

- **WHEN** se abre un pull request que cambia un endpoint del backend sin regenerar el cliente
- **THEN** la CI termina en rojo indicando que el cliente no está al día
