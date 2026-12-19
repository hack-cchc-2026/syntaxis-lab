# Spec Delta

## Purpose

Definir cómo se mide y paga cada partida (BMP), con sub-etapas, evidencias y documentos exigidos, para que el cálculo del estado de pago sea automático y trazable.

## ADDED Requirements

### Requirement: BMP por partida
The system SHALL let authorized users define for each item a measurement criterion, unit and one or more sub-stages, each with physical % and payment %.

#### Scenario: Definir BMP de estructura metálica
- **WHEN** oficina técnica define para "estructura metálica (t)" las sub-etapas suministro 30%, prearmado 20%, montaje 40% y entrega 10% de pago
- **THEN** la BMP queda guardada y el EDP paga cada tonelada según la sub-etapa alcanzada

#### Scenario: Porcentajes de pago que no suman 100
- **WHEN** las sub-etapas de una partida suman 95% de pago
- **THEN** el sistema no guarda y muestra cuánto falta para 100%

### Requirement: Evidencia y documentos exigidos
The system SHALL let each sub-stage declare required evidence (photo, video, document) and documents that condition payment, with the payable % when the document is missing.

#### Scenario: Protocolo faltante
- **WHEN** la sub-etapa montaje exige protocolo de torque y paga 70% sin él
- **THEN** el cálculo del EDP paga 70% de esa sub-etapa hasta que el protocolo se registre, y el agente lo pide al capataz

### Requirement: BMP estándar y por contrato
The system SHALL offer standard BMP templates by item type that can be copied to a contract item and adjusted.

#### Scenario: Usar plantilla
- **WHEN** oficina técnica aplica la plantilla "piping (m)" a una partida
- **THEN** la partida recibe una copia editable de las sub-etapas y cambios posteriores a la plantilla no la alteran

### Requirement: Versiones de la BMP
The system MUST keep BMP versions with an effective date, and payment statements MUST record the version they used.

#### Scenario: Cambio después de un EDP enviado
- **WHEN** se modifica la BMP de una partida después de enviar el EDP 6
- **THEN** el EDP 6 conserva sus montos y el EDP 7 usa la nueva versión
