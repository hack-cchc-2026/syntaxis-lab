# Spec Delta

## Purpose

Definir qué puede ver y hacer cada persona en cada proyecto mediante roles, permisos por módulo y acción, y perfiles, aplicados siempre en el backend.

## ADDED Requirements

### Requirement: Perfiles por proyecto
The system SHALL assign roles to people per project, so that one person MAY hold different roles in different projects.

#### Scenario: Persona con dos proyectos
- **WHEN** una persona es oficina técnica en el proyecto A y lectura en el proyecto B y cambia del A al B
- **THEN** el menú y las acciones disponibles cambian a los del rol lectura sin volver a iniciar sesión

### Requirement: Permisos por módulo y acción
The system SHALL grant permissions as combinations of module and action (ver, crear, editar, aprobar, eliminar) per role, editable by an administrator.

#### Scenario: Administrador cambia un permiso
- **WHEN** el administrador quita "aprobar" del módulo BMP al rol oficina técnica y guarda
- **THEN** desde la siguiente request ninguna persona con ese rol puede aprobar una BMP, y el cambio queda en la auditoría con autor y fecha

### Requirement: Aplicación de permisos en la API
The API MUST reject with 403 every action the person lacks permission for in the project of the request, regardless of what the interface shows.

#### Scenario: Capataz intenta validar avance
- **WHEN** un capataz llama directamente al endpoint de validación de avances
- **THEN** la API responde 403 y no cambia ningún dato

### Requirement: Mandante limitado a sus contratos
The system MUST show a mandante only the payment statements, evidence and BMP of contracts where their company is the client.

#### Scenario: Mandante busca otro contrato
- **WHEN** un usuario mandante pide un EDP de un contrato de otra empresa mandante
- **THEN** la API responde 404 como si no existiera

### Requirement: Capataz sin acceso al estado de pago
The system MUST NOT expose payment statements, amounts, unit prices or BMP payment percentages to people whose only role in the project is capataz; the API SHALL omit those fields and deny those endpoints.

#### Scenario: Capataz pide un EDP
- **WHEN** un capataz llama a un endpoint de estado de pago o de precios
- **THEN** la API responde 403 y las respuestas de tareas y reportes que sí recibe no incluyen montos

### Requirement: Datos del usuario actual
The system SHALL expose the authenticated person's profile, projects, roles and effective permissions in one request.

#### Scenario: Carga inicial de la interfaz
- **WHEN** la web o la app inicia con una sesión válida
- **THEN** recibe en `GET /me` la persona, sus perfiles por proyecto y la lista de permisos efectivos del proyecto activo
