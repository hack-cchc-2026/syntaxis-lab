# Spec Delta

## Purpose

Armar el estado de pago del período sin digitación, dejar a las personas solo la revisión y obtener la decisión del mandante partida por partida, con cada monto trazable a su evidencia.

## ADDED Requirements

### Requirement: Armado automático del EDP
The system SHALL build the payment statement at the cut-off date from validated quantities, applying price times quantity per the BMP version in force, retention, advance amortization and readjustment.

#### Scenario: Corte del período
- **WHEN** llega el día de corte del contrato
- **THEN** el sistema arma el EDP con todas las partidas con avance validado o propuesto, calcula bruto, retención, amortización, reajuste y neto, y lo deja en revisión sin intervención humana

#### Scenario: Montos solo del código
- **WHEN** se revisa la trazabilidad de cualquier monto del EDP
- **THEN** el monto proviene del cálculo de cantidad por precio según la BMP, nunca de un texto del modelo

### Requirement: Bandeja de revisión
The system SHALL present to technical office only the lines that need human judgment (confidence below threshold, missing documents, large amounts), with evidence and the agent's explanation.

#### Scenario: Revisión enfocada
- **WHEN** oficina técnica abre la bandeja de un EDP de 43 partidas donde 36 superan el umbral
- **THEN** ve 7 partidas para revisar y puede validar las 36 restantes en lote

### Requirement: Decisiones de oficina técnica
The system SHALL let technical office validate, partially validate, request backup from the foreman or flag each line, recording who and when.

#### Scenario: Validar parcial
- **WHEN** oficina técnica valida al 70% una partida sin protocolo
- **THEN** el EDP paga 70% de esa sub-etapa y deja el 30% pendiente para el siguiente período

### Requirement: Envío e inmutabilidad
The system SHALL generate a PDF with summary, line detail and photo annex, send the statement to the client, and MUST freeze it once sent; corrections create a new revision.

#### Scenario: Enviar al mandante
- **WHEN** oficina técnica envía el EDP 7
- **THEN** el mandante lo ve en su portal con el PDF y el EDP 7 ya no se puede editar

### Requirement: Decisión del mandante
The system SHALL let the client approve, comment, request backup or reject each line and approve the whole statement.

#### Scenario: Observación del mandante
- **WHEN** el mandante observa la partida de piping pidiendo otra foto
- **THEN** oficina técnica recibe la observación, el agente pide la foto al capataz y la observación queda en la memoria del mandante

### Requirement: Memoria de observaciones
The system SHALL remember the client's past comments and rejections and flag similar lines in the next statement before sending.

#### Scenario: Rechazo recurrente
- **WHEN** el mandante rechazó en el EDP 6 una partida por falta de protocolo
- **THEN** al armar el EDP 7 el sistema marca las partidas sin protocolo como riesgo de rechazo
