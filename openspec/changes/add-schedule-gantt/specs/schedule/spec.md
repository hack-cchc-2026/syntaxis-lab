# Spec Delta

## Purpose

Mantener el programa de obra como Carta Gantt editable, con dependencias, responsables y ruta crítica, conectado al avance validado de terreno y a Primavera P6.

## ADDED Requirements

### Requirement: Vista Gantt
The system SHALL show the project schedule as a table (ID, task, responsible, start, finish, predecessors, %) aligned with time bars, with day, week and month scales and a today line.

#### Scenario: Abrir el programa
- **WHEN** planificación abre Programa en un proyecto con 200 tareas
- **THEN** ve la jerarquía CWA > CWP > IWP con barras, avance y la línea de hoy en menos de 2 segundos

### Requirement: Edición de tareas
The system SHALL let authorized users create, edit and delete tasks, milestones and summaries, move a task by dragging its bar and change its duration by dragging its edge.

#### Scenario: Mover una tarea
- **WHEN** planificación arrastra IWP-215 tres días a la derecha
- **THEN** las fechas se actualizan, las sucesoras con dependencia se recalculan y el cambio queda en el historial con autor y hora

#### Scenario: Usuario sin permiso
- **WHEN** un usuario con rol lectura intenta arrastrar una barra
- **THEN** la barra no se mueve y la API rechazaría el cambio con 403

### Requirement: Predecesoras
The system SHALL support finish-to-start, start-to-start, finish-to-finish and start-to-finish dependencies with lag in days, and MUST reject dependencies that create a cycle.

#### Scenario: Ciclo
- **WHEN** se agrega IWP-211 como sucesora de IWP-215 y ya existe la cadena IWP-211 → IWP-214 → IWP-215
- **THEN** el sistema no guarda y muestra la cadena que forma el ciclo

### Requirement: Responsables y cuadrillas
The system SHALL assign a responsible person and a crew to each task, chosen from the project's active people and crews.

#### Scenario: Tareas del capataz
- **WHEN** una tarea del turno de hoy tiene como cuadrilla Montaje 2
- **THEN** aparece en la pantalla Hoy de la app del capataz de Montaje 2 en ese turno

### Requirement: Filtros
The system SHALL filter the Gantt by area, crew, responsible, status and critical path, combinable, keeping parent rows of matching tasks visible.

#### Scenario: Solo ruta crítica de una cuadrilla
- **WHEN** planificación filtra cuadrilla Montaje 2 y activa ruta crítica
- **THEN** solo ve las tareas críticas de Montaje 2 con sus resúmenes padre

### Requirement: Ruta crítica e impacto
The system SHALL compute the critical path and total float, and SHALL show before saving which successors and milestones a change would move.

#### Scenario: Vista previa de impacto
- **WHEN** planificación cambia el fin de IWP-214 al 26-12 en el editor
- **THEN** antes de guardar ve que IWP-215 se corre 3 días y que el hito de entrega mecánica no cambia por su holgura

### Requirement: Avance desde terreno
The system SHALL update task progress from field progress validated by technical office.

#### Scenario: Avance validado
- **WHEN** oficina técnica valida 100% físico de IWP-214
- **THEN** la barra de IWP-214 muestra 100% y la curva S se recalcula

### Requirement: Intercambio con P6
The system SHALL import and export Primavera P6 .xer files, previewing new activities and date changes before applying them.

#### Scenario: Importar revisión del programa
- **WHEN** planificación sube un .xer con 3 actividades nuevas y 5 fechas cambiadas
- **THEN** ve la lista de cambios y elige aplicarlos; los steps de la BMP se generan para las actividades nuevas
