# Design

## Context

El prototipo tiene lógica de .xer y steps en `frontend/src/standalone/plan.js` (P6 nivel 4 = IWP, bajado a steps con las sub-etapas de la BMP). Se porta al backend.

## Goals / Non-Goals

**Goals:**
- Edición directa en la Gantt con guardado inmediato y deshacer del último cambio.
- Ruta crítica confiable para filtrar y para que el agente priorice.

**Non-Goals:**
- Nivelación de recursos, líneas base múltiples, calendarios por recurso.

## Decisions

1. **SVAR React Gantt (edición MIT)** para la grilla, barras, arrastre, enlaces y editor. Alternativas: frappe-gantt (sin grilla editable ni tipos de enlace), DHTMLX Gantt (licencia GPL o pagada), construir desde cero (no alcanza el tiempo). Lo que la edición MIT no traiga (por ejemplo ruta crítica automática) lo calcula el backend y se pinta con clases CSS por tarea.
2. **CPM en el backend** (forward/backward pass con los cuatro tipos de enlace y desfases, días hábiles del calendario del proyecto). Una sola fuente para la web, el agente y el war room.
3. **Detección de ciclos** al crear una dependencia (DFS); la API responde 422 con el camino del ciclo.
4. **Vista previa de impacto**: `POST /tareas/{id}/simular` devuelve tareas e hitos que se mueven y la holgura resultante, sin guardar.
5. **Guardado optimista** con versión por tarea para evitar pisar cambios de otra persona (409 si cambió).
6. **Filtros en el cliente** sobre el programa cargado (cientos de tareas en la demo), con ruta crítica e hijos visibles.

## Risks / Trade-offs

- [La edición MIT de SVAR no cubre un caso] → Revisar temprano en la tarea 1.1; plan B: frappe-gantt + tabla propia.
- [Diferencias de fechas con P6 por calendarios] → En la demo, calendario único lunes a sábado; documentar.
