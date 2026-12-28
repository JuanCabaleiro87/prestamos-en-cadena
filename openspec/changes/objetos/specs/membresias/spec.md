# membresias

## MODIFIED Requirements

### Requirement: Quitar a un miembro

El administrador SHALL poder quitar a un miembro de su grupo. MUST NOT poder quitarse a sí mismo, ni quitar a un miembro que tiene en su poder objetos de otros, o que tiene objetos propios prestados, dentro de ese grupo (RN-08). Al quitarlo, los objetos del miembro que estaban en ese grupo MUST quedar sin grupo (S-04).

#### Scenario: Miembro quitado

- **WHEN** el administrador quita a un miembro sin objetos en juego
- **THEN** la respuesta es 204 y el usuario ya no es miembro ni ve el grupo

#### Scenario: Los objetos del miembro quitado quedan sin grupo

- **WHEN** el administrador quita a un miembro que tenía objetos propios disponibles en el grupo
- **THEN** esos objetos quedan sin grupo, siguen siendo de su dueño y dejan de aparecer en el listado del grupo

#### Scenario: Quitarse a sí mismo

- **WHEN** el administrador intenta quitarse a sí mismo
- **THEN** la respuesta es 409 con un mensaje de que el administrador no puede dejar su grupo

#### Scenario: Miembro con objetos en juego

- **WHEN** el administrador intenta quitar a un miembro que tiene objetos de otros o tiene objetos propios prestados en el grupo
- **THEN** la respuesta es 409 con un mensaje de que primero tiene que devolverse todo, y sigue siendo miembro

#### Scenario: Usuario que no es miembro

- **WHEN** el administrador intenta quitar a alguien que no es miembro del grupo
- **THEN** la respuesta es 404

### Requirement: Salir de un grupo

Un miembro SHALL poder salir de un grupo cuando quiera, con la misma restricción de RN-08. El administrador MUST NOT poder salir de su propio grupo (RN-08a). Al salir, los objetos del miembro que estaban en ese grupo MUST quedar sin grupo (S-04).

#### Scenario: Salida

- **WHEN** un miembro sin objetos en juego sale del grupo
- **THEN** la respuesta es 204 y deja de ver el grupo

#### Scenario: Sus objetos quedan sin grupo

- **WHEN** un miembro con objetos propios disponibles en el grupo sale de él
- **THEN** esos objetos quedan sin grupo y dejan de aparecer en el listado del grupo, y los de sus otros grupos quedan como estaban

#### Scenario: El administrador intenta salir

- **WHEN** el administrador intenta salir de su grupo
- **THEN** la respuesta es 409 con un mensaje de que el administrador no puede dejar su grupo

#### Scenario: Salir con objetos en juego

- **WHEN** un miembro que tiene objetos de otros o tiene objetos propios prestados en el grupo intenta salir
- **THEN** la respuesta es 409 con un mensaje de que primero tiene que devolver todo, y sigue siendo miembro
