# Proposal

## Why

Es el corazón del pitch: confeccionar un EDP cuesta 0 HH y las personas solo revisan. El prototipo demostró el flujo en el navegador con datos fijos; hay que llevarlo al backend con datos reales del sistema (sintéticos en la demo), permisos y trazabilidad.

## What Changes

- Agente de terreno: recibe reportes de la app (foto, audio, texto), identifica cuadrilla, turno y tarea, propone avance por IWP y sub-etapa con nivel de confianza, pide evidencia faltante, registra causas de no avance y propone tareas alternativas.
- Streaming de los pasos del agente (SSE) para la app y la web.
- Armado del EDP al corte: cantidades validadas, precio por cantidad según BMP, retención, amortización de anticipo y reajuste. El código calcula; el modelo nunca entrega montos.
- Bandeja de revisión de oficina técnica con evidencia y explicación del agente; validar, validar parcial, pedir respaldo, observar.
- PDF del EDP con anexo fotográfico; envío al mandante.
- Portal del mandante: aprobar, observar, pedir respaldo o rechazar por partida.
- Memoria de observaciones del mandante para anticipar rechazos.

## Capabilities

### New Capabilities
- `field-reporting-agent`: interpretación de reportes de terreno y conversación del agente con el capataz.
- `payment-statement`: armado, revisión, envío y aprobación del estado de pago con trazabilidad a la evidencia.

### Modified Capabilities

## Impact

- Backend: `app/agentes/` (portado de `agents.py` y `standalone/api.js` del prototipo), `app/edp/`, endpoints `/reportes`, `/reportes/{id}/eventos`, `/hoy`, `/contratos/{id}/edp`, `/edp/{id}`, `/edp/{id}/pdf`.
- Web: bandeja de revisión, vista del EDP, portal del mandante.
- Dependencias: SDK de Anthropic (Python), generación de PDF (WeasyPrint o ReportLab), transcripción de audio.
- Depende de `add-auth-roles`, `add-master-data` (BMP) y `add-schedule-gantt` (tareas del turno).
