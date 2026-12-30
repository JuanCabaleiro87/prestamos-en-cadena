## ADDED Requirements

### Requirement: Cadena reservada al dueño

La cadena de custodia de un objeto MUST estar reservada a su dueño (RN-29a). Un miembro del grupo del objeto que la pida, incluido el administrador, MUST recibir 403; quien no puede ver el objeto, 404.

#### Scenario: Un miembro pide la cadena

- **WHEN** un miembro del grupo pide la cadena de un objeto de otro
- **THEN** la respuesta es 403 con un mensaje de que solo el dueño puede verla

#### Scenario: Quien no ve el objeto

- **WHEN** un usuario que no es miembro del grupo pide la cadena de un objeto
- **THEN** la respuesta es 404
