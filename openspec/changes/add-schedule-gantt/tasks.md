# Tasks

## 1. Backend del programa

- [ ] 1.1 Prueba de concepto de SVAR React Gantt (MIT) con 200 tareas, enlaces FC/CC/FF/CF, arrastre y editor; decidir plan B si falta algo (anotar en design.md)
- [ ] 1.2 Migraciones de tarea, dependencia y tarea_historial; endpoints CRUD con permiso Programa y control de versión (409); pruebas
- [ ] 1.3 Servicio CPM con los cuatro tipos de enlace, desfase y calendario del proyecto; pruebas con un programa de 10 tareas de resultado conocido
- [ ] 1.4 Detección de ciclos (422 con el camino); prueba
- [ ] 1.5 Endpoint de simulación de impacto sin guardar; prueba con el caso IWP-214 → IWP-215 → hito
- [ ] 1.6 Portar import/export .xer del prototipo (`plan.js`) al backend; prueba con el .xer de ejemplo sintético

## 2. Pantalla Programa

- [ ] 2.1 Gantt con tabla, barras, jerarquía, escala día/semana/mes y línea de hoy en la dirección de diseño elegida; verificar con la semilla
- [ ] 2.2 Edición: crear, arrastrar, redimensionar, editor lateral con responsable, cuadrilla, fechas, predecesoras y restricción; verificar guardado y recarga
- [ ] 2.3 Filtros combinables y resaltado de ruta crítica; verificar el escenario "Solo ruta crítica de una cuadrilla"
- [ ] 2.4 Vista previa de impacto en el editor antes de guardar; verificar el escenario del spec
- [ ] 2.5 Importar y exportar .xer desde la pantalla; verificar con el archivo de ejemplo

## 3. Integración

- [ ] 3.1 Actualizar avance de tareas al validar avance en `add-edp-review`; prueba de integración
- [ ] 3.2 (Opcional) Cambio en lenguaje natural vía asistente: propuesta, confirmación y aviso al capataz; verificar con "mueve el grating al lunes"
