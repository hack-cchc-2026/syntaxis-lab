# Spec Delta

## Purpose

Permitir que oficina técnica y administración mantengan los datos mínimos de cada proyecto que necesitan el programa, la app de terreno y el estado de pago.

## ADDED Requirements

### Requirement: Mantenedor de contratos
The system SHALL let authorized users create, edit and deactivate contracts with type (unit price or lump sum), currency, retention %, advance %, readjustment (UF or none) and cut-off day.

#### Scenario: Crear contrato a precio unitario
- **WHEN** oficina técnica crea un contrato a precio unitario con retención 5%, anticipo 10% y reajuste UF
- **THEN** el contrato queda disponible para cargar partidas y para armar EDP con esas reglas

#### Scenario: Retención inválida
- **WHEN** alguien ingresa una retención mayor a 100% o negativa
- **THEN** el sistema no guarda y muestra el error junto al campo

### Requirement: Itemizado de partidas
The system SHALL maintain contract items with code, description, unit, contract quantity and unit price, and show the computed total.

#### Scenario: Código duplicado
- **WHEN** se intenta crear una partida con un código que ya existe en el mismo contrato
- **THEN** el sistema no guarda e indica qué partida usa ese código

### Requirement: Cuadrillas, turnos y personas
The system SHALL maintain crews with specialty, shift assignments with a foreman per shift and headcount, shifts with start and end time, and people with name, email, phone and crew.

#### Scenario: Capataz por turno
- **WHEN** se asigna la cuadrilla Montaje 2 al turno día con capataz A y al turno noche con capataz B
- **THEN** los reportes enviados por A entre 08:00 y 20:00 y por B entre 20:00 y 08:00 quedan asociados a esa cuadrilla y turno

### Requirement: Eliminación segura
The system MUST NOT delete records referenced by field reports, schedule tasks or payment statements; it SHALL deactivate them instead.

#### Scenario: Desactivar cuadrilla con reportes
- **WHEN** se elimina una cuadrilla que tiene reportes
- **THEN** queda inactiva, deja de aparecer en listas de selección y sus reportes históricos se mantienen

### Requirement: Validación de RUT
The system SHALL validate Chilean RUT check digits for companies and people that have one.

#### Scenario: RUT con dígito incorrecto
- **WHEN** se ingresa un RUT cuyo dígito verificador no corresponde
- **THEN** el sistema no guarda y muestra "RUT inválido"
