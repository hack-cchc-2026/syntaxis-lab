# Spec Delta

## Purpose

Convertir los reportes de terreno (foto, audio, texto) en avance propuesto por tarea y sub-etapa, conversando con el capataz para completar la evidencia y proponer alternativas cuando no puede avanzar.

## ADDED Requirements

### Requirement: Identificación del contexto
The agent SHALL identify crew, shift and most likely task of each report from the sender, time, location text and the shift's tasks.

#### Scenario: Reporte en turno noche
- **WHEN** el capataz del turno noche de Montaje 2 envía un reporte a las 23:10
- **THEN** el reporte queda asociado a Montaje 2, turno noche, y el agente propone primero las tareas de ese turno

### Requirement: Avance propuesto con confianza
The agent SHALL propose progress per task and sub-stage with quantity and a confidence level, and MUST NOT produce monetary amounts.

#### Scenario: Foto clara
- **WHEN** llega una foto clara de 12 arriostramientos instalados con el texto "listos los del eje C"
- **THEN** el agente propone IWP-214, sub-etapa montaje, 12 de 12, con confianza sobre el umbral

#### Scenario: Foto borrosa
- **WHEN** la foto no permite contar los elementos
- **THEN** la confianza queda bajo el umbral, el avance va a revisión de oficina técnica y el agente pide otra foto al capataz

### Requirement: Evidencia faltante
The agent SHALL ask the foreman for the evidence or documents that the item's BMP requires and that are missing.

#### Scenario: Protocolo faltante
- **WHEN** la sub-etapa montaje exige protocolo de torque y no está registrado
- **THEN** el agente lo pide al capataz con respuestas rápidas ("Sacar foto del protocolo", "Lo tiene calidad")

### Requirement: Causa de no avance y alternativas
The agent MUST record the cause when a crew could not progress and SHALL propose 2 to 3 ready tasks compatible with that cause.

#### Scenario: Falta de materiales
- **WHEN** el capataz informa que no llegaron los pernos
- **THEN** la causa queda como materiales, se avisa a oficina técnica y el agente propone tareas de la cuadrilla que no dependen de esos pernos

### Requirement: Pasos visibles
The system SHALL stream the agent's steps to the app and web while it works.

#### Scenario: Procesando una foto
- **WHEN** el agente procesa un reporte
- **THEN** la interfaz muestra en orden pasos como "Identifiqué la cuadrilla", "Revisé la foto", "Busqué el protocolo" antes de la respuesta final

### Requirement: Respuesta sin montos para el capataz
The agent MUST NOT include amounts, prices or payment statement data in any message addressed to a person with the capataz role.

#### Scenario: Avance que suma al EDP
- **WHEN** un reporte del capataz genera avance pagable
- **THEN** la respuesta al capataz menciona tarea, cantidad y avance físico, y el monto solo aparece en la bandeja de oficina técnica
