# Design

## Context

El prototipo tiene la lógica en `frontend/src/standalone/api.js` (agentes, motor AWP, curva S, EDP) y una versión Python de referencia (`backend/app/agents.py`, `engine.py`). Regla validada: el LLM interpreta, el código calcula.

## Goals / Non-Goals

**Goals:**
- Flujo de punta a punta: reporte en la app → avance propuesto → revisión OT → EDP → PDF → decisión del mandante.
- Cada monto trazable a reportes, evidencias y regla de la BMP.

**Non-Goals:**
- Facturación electrónica, firma electrónica avanzada, integración con ERP.

## Decisions

1. **Salida estructurada del modelo**: el agente devuelve JSON validado (tarea, sub-etapa, cantidad, confianza, evidencia faltante, causa de no avance) con herramientas (tool use). Nunca montos. El motor de EDP en Python calcula todo.
2. **Modelo y esfuerzo configurables** (Claude Opus por defecto), con modo simulado por reglas fijas cuando no hay API key, como en el prototipo.
3. **Umbral de confianza** configurable por proyecto (85% por defecto): sobre el umbral el avance queda "propuesto alto" y OT puede validar en lote; bajo el umbral va a la bandeja con explicación.
4. **Filtro por rol en la respuesta del agente**: cuando el destinatario es capataz, el prompt y un filtro de salida eliminan montos y precios (decisión del equipo, 19 dic). Prueba automatizada que busca cifras en pesos en respuestas a capataces.
5. **SSE** para pasos del agente: eventos `paso`, `texto`, `resultado`, `error`.
6. **PDF en el backend** (WeasyPrint desde plantilla HTML) para que mandante y OT bajen el mismo documento.
7. **Inmutabilidad**: al enviar, el EDP se congela con la versión de BMP usada; una corrección crea una revisión.

## Risks / Trade-offs

- [Alucinación en la lectura de fotos] → Confianza visible, umbral, revisión humana y nunca montos desde el modelo.
- [Latencia del modelo en la demo] → Streaming de pasos y modo simulado como respaldo.
- [Costo] → Imágenes comprimidas en el teléfono; esfuerzo medio por defecto.
