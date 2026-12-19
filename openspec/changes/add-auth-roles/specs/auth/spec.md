# Spec Delta

## Purpose

Identificar a cada persona que usa la web o la app Android, con Google o con correo y clave, y mantener su sesión de forma segura.

## ADDED Requirements

### Requirement: Inicio de sesión con Google
The system SHALL allow a registered person to sign in with their Google account on the web and on the Android app.

#### Scenario: Persona registrada entra con Google
- **WHEN** una persona cuyo correo existe en el sistema elige "Continuar con Google" y autoriza
- **THEN** entra a la pantalla de inicio de su rol en el último proyecto que usó

#### Scenario: Cuenta de Google no registrada
- **WHEN** una cuenta de Google cuyo correo no está registrado ni invitado intenta entrar
- **THEN** el sistema no crea sesión y muestra "Tu cuenta no tiene acceso. Pide una invitación al administrador del proyecto."

### Requirement: Inicio de sesión con correo y clave
The system SHALL allow a registered person to sign in with email and a password of at least 8 characters, without a second factor.

#### Scenario: Credenciales correctas
- **WHEN** una persona registrada ingresa su correo y clave correctos
- **THEN** entra sin que se le pida un código adicional

#### Scenario: Credenciales incorrectas
- **WHEN** el correo o la clave no coinciden
- **THEN** el sistema muestra "Correo o clave incorrectos" sin revelar cuál de los dos falló

### Requirement: Sesión y cierre de sesión
The system SHALL keep the session active and MUST reject expired or invalid tokens in every API request.

#### Scenario: Token inválido
- **WHEN** una request llega a la API con un token vencido, alterado o ausente
- **THEN** la API responde 401 y la interfaz vuelve a la pantalla de ingreso

#### Scenario: Cerrar sesión
- **WHEN** la persona elige "Cerrar sesión"
- **THEN** la sesión se invalida en el dispositivo y la siguiente request responde 401
