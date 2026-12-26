# autenticacion Specification

## Purpose

Permite que una persona cree una cuenta con usuario y contraseña, inicie y cierre sesión, y que la aplicación sepa en cada request quién es.

## Requirements

### Requirement: Registro con usuario y contraseña

El sistema SHALL permitir registrarse con un nombre de usuario de 3 a 20 caracteres (letras, números y guión bajo) y una contraseña de 8 a 128 caracteres, sin reglas de composición. El pedido MUST rechazarse si trae campos que no sean el usuario y la contraseña.

#### Scenario: Registro exitoso

- **WHEN** alguien se registra con `juan_99` y una contraseña de 8 caracteres o más
- **THEN** se crea la cuenta, la respuesta es 201 con su id y su usuario, y la sesión queda iniciada

#### Scenario: Datos inválidos

- **WHEN** alguien se registra con un usuario de 2 caracteres, con caracteres fuera de los permitidos o con una contraseña de menos de 8 o de más de 128
- **THEN** la respuesta es 422 con un error por cada campo inválido y no se crea la cuenta

#### Scenario: Campos de más

- **WHEN** el pedido de registro incluye un campo `role` con valor `admin`
- **THEN** la respuesta es 422 y no se crea ninguna cuenta

### Requirement: Nombres de usuario únicos sin distinguir mayúsculas

El nombre de usuario SHALL ser único sin distinguir mayúsculas de minúsculas y MUST guardarse en minúsculas. La unicidad MUST mantenerse aunque dos registros con el mismo nombre lleguen al mismo tiempo.

#### Scenario: Usuario ya tomado

- **WHEN** existe `juan` y alguien intenta registrarse como `Juan`
- **THEN** la respuesta es 409 y no se crea la cuenta

#### Scenario: Se guarda en minúsculas

- **WHEN** alguien se registra como `Mati_Taladro`
- **THEN** la cuenta queda con el usuario `mati_taladro`

#### Scenario: Registros simultáneos

- **WHEN** llegan al mismo tiempo dos registros con el usuario `mati`
- **THEN** uno responde 201, el otro 409, y existe una sola cuenta `mati`

### Requirement: Contraseñas nunca en texto plano

La contraseña SHALL guardarse solo como hash con un algoritmo diseñado para contraseñas. Ni la contraseña ni su hash MUST aparecer en ninguna respuesta de la API ni en los logs.

#### Scenario: Respuestas sin datos sensibles

- **WHEN** se registra una cuenta, se inicia sesión o se consulta el usuario actual
- **THEN** la respuesta incluye solo el id y el usuario, sin la contraseña ni su hash

#### Scenario: Hash en la base

- **WHEN** se registra una cuenta
- **THEN** la base guarda un hash distinto de la contraseña, que verifica la contraseña original

### Requirement: Inicio de sesión

El sistema SHALL iniciar sesión con el usuario (sin distinguir mayúsculas) y la contraseña. Ante credenciales incorrectas, MUST responder igual, y en un tiempo comparable, tanto si el usuario no existe como si la contraseña es incorrecta.

#### Scenario: Credenciales correctas

- **WHEN** alguien ingresa `JUAN_99` con la contraseña correcta de `juan_99`
- **THEN** la respuesta es 200 con el id y el usuario `juan_99`, y la sesión queda iniciada

#### Scenario: Credenciales incorrectas

- **WHEN** alguien ingresa un usuario inexistente, o uno existente con la contraseña incorrecta
- **THEN** la respuesta es 401 con el mismo mensaje en los dos casos y no se inicia sesión

### Requirement: Límite de intentos en el registro y el inicio de sesión

El inicio de sesión y el registro SHALL aceptar como máximo 5 intentos por minuto desde un mismo origen, cada uno con su propio contador y además del límite general de la API.

#### Scenario: Demasiados intentos de inicio de sesión

- **WHEN** desde un mismo origen se hacen 6 intentos de inicio de sesión en un minuto
- **THEN** el sexto recibe 429, y vuelve a aceptar intentos cuando pasa el minuto

#### Scenario: Demasiados registros

- **WHEN** desde un mismo origen se hacen 6 intentos de registro en un minuto
- **THEN** el sexto recibe 429

### Requirement: Sesión en cookie httpOnly

La sesión SHALL viajar en una cookie httpOnly con `SameSite=Lax`, válida por 7 días desde el registro o el inicio de sesión, y marcada `Secure` salvo que la configuración lo desactive para desarrollo local. El token MUST NOT viajar en el cuerpo de las respuestas.

#### Scenario: Cookie de sesión

- **WHEN** un registro o un inicio de sesión es exitoso
- **THEN** la respuesta incluye `Set-Cookie` con la sesión, `HttpOnly`, `SameSite=Lax` y una duración de 7 días, y el cuerpo no incluye el token

#### Scenario: Sesión vencida

- **WHEN** llega un request con una cookie de sesión emitida hace más de 7 días
- **THEN** se trata como un request sin sesión

#### Scenario: Sesión alterada

- **WHEN** llega un request con una cookie de sesión mal firmada o modificada
- **THEN** se trata como un request sin sesión

### Requirement: Solo cuerpos JSON

Los endpoints de autenticación SHALL aceptar solo cuerpos JSON, para que un formulario de otro sitio no pueda enviarlos sin que el navegador pida permiso antes.

#### Scenario: Formulario de otro sitio

- **WHEN** llega un inicio de sesión con `Content-Type: application/x-www-form-urlencoded`
- **THEN** la respuesta es un error 4xx y no se inicia sesión

### Requirement: Cierre de sesión

El sistema SHALL cerrar la sesión borrando la cookie, tenga o no una sesión vigente quien lo pide.

#### Scenario: Salir

- **WHEN** un usuario con sesión cierra sesión
- **THEN** la respuesta es 204 y borra la cookie, y los requests siguientes se tratan como sin sesión

#### Scenario: Salir sin sesión

- **WHEN** alguien sin sesión, o con la sesión vencida, cierra sesión
- **THEN** la respuesta es 204 y borra la cookie

### Requirement: Usuario actual

El sistema SHALL informar quién tiene la sesión iniciada, con datos leídos de la base en ese momento.

#### Scenario: Con sesión

- **WHEN** un usuario con sesión consulta el usuario actual
- **THEN** la respuesta es 200 con su id y su usuario

#### Scenario: Sin sesión

- **WHEN** alguien sin sesión consulta el usuario actual
- **THEN** la respuesta es 401

#### Scenario: Cuenta borrada

- **WHEN** la cuenta de una sesión todavía vigente se borró de la base
- **THEN** la consulta responde 401

### Requirement: Pantallas de registro e inicio de sesión

El frontend SHALL ofrecer pantallas de registro e inicio de sesión que validen los datos antes de enviarlos y muestren los errores del servidor. Al terminar bien, MUST llevar al destino de vuelta (`?next=`) solo si es una ruta de este sitio, y si no a la página inicial. El enlace entre las dos pantallas conserva el destino.

#### Scenario: Validación en el formulario

- **WHEN** alguien escribe un usuario de 2 caracteres en el registro
- **THEN** se muestra el error en el campo y no se envía el pedido

#### Scenario: Usuario tomado

- **WHEN** el servidor responde que el usuario ya existe
- **THEN** el formulario muestra ese error en el campo usuario

#### Scenario: Credenciales incorrectas

- **WHEN** el servidor rechaza el inicio de sesión por credenciales incorrectas
- **THEN** el formulario muestra un error general, sin decir cuál de los dos datos falló

#### Scenario: Demasiados intentos

- **WHEN** el servidor responde 429 a un inicio de sesión o un registro
- **THEN** el formulario muestra un mensaje que pide esperar un rato

#### Scenario: Ingreso con destino de vuelta

- **WHEN** alguien inicia sesión correctamente desde `/ingresar?next=/grupos`
- **THEN** se lo lleva a `/grupos`

#### Scenario: Registro con destino de vuelta

- **WHEN** alguien pasa de `/ingresar?next=/grupos` a la pantalla de registro y se registra
- **THEN** se lo lleva a `/grupos`

#### Scenario: Destino externo

- **WHEN** el destino de vuelta apunta a otro sitio, como `//ejemplo.com`
- **THEN** se lo lleva a la página inicial

### Requirement: Usuario visible y salida

Con la sesión iniciada, el frontend SHALL mostrar en el encabezado el usuario actual y un botón para salir, que cierra la sesión y lleva a la pantalla de inicio de sesión.

#### Scenario: Encabezado con sesión

- **WHEN** un usuario con sesión abre la página inicial
- **THEN** el encabezado muestra su usuario y el botón "Salir"

#### Scenario: Salir desde el encabezado

- **WHEN** el usuario aprieta "Salir"
- **THEN** se cierra la sesión y se lo lleva a `/ingresar`
