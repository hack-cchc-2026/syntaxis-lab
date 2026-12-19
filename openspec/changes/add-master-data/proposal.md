# Proposal

## Why

El agente solo puede armar un EDP si conoce el contrato, el itemizado y cómo se mide y paga cada partida. En el prototipo esos datos estaban fijos en código; falta que oficina técnica los mantenga, y en particular falta el mantenedor de la base de medición y pago (BMP).

## What Changes

- Mantenedores de datos mínimos: empresas, proyectos, contratos, itemizado de partidas, cuadrillas, turnos y personas.
- Mantenedor de BMP por partida: criterio de medición, sub-etapas con % físico y % de pago, evidencia y documentos exigidos.
- BMP estándar por tipo de partida que se copia y ajusta por contrato; versiones con fecha de vigencia.
- Estructura AWP (CWA, CWP, IWP), catálogo de causas de no avance y calendario de días no laborables.
- Semilla sintética de la obra de demo (montaje industrial).

## Capabilities

### New Capabilities
- `master-data`: mantención de empresas, proyectos, contratos, partidas, cuadrillas, turnos, personas, AWP y catálogos.
- `measurement-payment-basis`: definición y versionado de la BMP de cada partida y su uso para calcular lo pagable.

### Modified Capabilities

## Impact

- Backend: modelos, migraciones y endpoints CRUD bajo `/proyectos`, `/contratos`, `/partidas`, `/cuadrillas`, `/turnos`, `/personas`, `/partidas/{id}/bmp`.
- Web: pantallas de mantenedores con tabla, filtro y formulario lateral; editor de BMP.
- Lo consumen `add-schedule-gantt` (cuadrillas, responsables, AWP), `add-foreman-mobile-app` (turnos, cuadrillas) y `add-edp-review` (contrato, partidas, BMP).
