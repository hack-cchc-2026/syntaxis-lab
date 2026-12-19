# Proposal

## Why

Planificación necesita mantener el programa dentro del sistema para que el agente sepa qué toca hoy a cada cuadrilla y para que el avance validado actualice las tareas. Hoy el prototipo solo importa y exporta .xer y muestra un trisemanal; falta una Carta Gantt editable con predecesoras, responsables, fechas y filtros.

## What Changes

- Carta Gantt con tabla y barras: crear, editar, eliminar, mover y redimensionar tareas, hitos y resúmenes (CWA > CWP > IWP > step).
- Predecesoras FC, CC, FF y CF con desfase; detección de ciclos.
- Responsable y cuadrilla por tarea.
- Filtros combinables (área, cuadrilla, responsable, estado, ruta crítica) y escala día, semana y mes.
- Ruta crítica (CPM) calculada en el backend.
- Vista previa del impacto de un cambio en sucesoras e hitos.
- Importación y exportación .xer (portada del prototipo).
- Avance de tareas actualizado desde reportes validados.
- Opcional: cambios al programa pedidos en lenguaje natural al asistente.

## Capabilities

### New Capabilities
- `schedule`: programa de obra con tareas, dependencias, responsables, ruta crítica, edición en Gantt e intercambio con P6.

### Modified Capabilities

## Impact

- Backend: modelos `tarea`, `dependencia`, `tarea_historial`; servicio CPM; endpoints `/proyectos/{id}/tareas`, `/dependencias`, `/ruta-critica`, `/xer`.
- Web: pantalla Programa con SVAR React Gantt.
- Depende de `add-master-data` (cuadrillas, personas, AWP) y `add-auth-roles` (permiso Programa).
