# Proposal

## Why

El EDP 0 HH depende de que el capataz reporte sin esfuerzo desde terreno. Telegram sirvió para validar la idea, pero el equipo quiere una app Android propia, el "amigo de obra cercano" del capataz: que le diga qué hacer hoy, que entienda una foto o un audio, y que le proponga alternativas cuando no puede avanzar.

## What Changes

- App Android (Expo) con ingreso por Google o correo y clave, sin doble factor.
- Pantalla Hoy: tareas del turno de su cuadrilla, avance y la evidencia o documentos que faltan para cerrarlas.
- El capataz no ve el estado de pago ni montos: solo controla e informa avances (decisión del equipo, 19 dic).
- Conversación con el agente: foto (cámara o galería), audio y texto; respuestas rápidas.
- "No pude avanzar": causa registrada y 2 a 3 tareas alternativas listas para el turno.
- Avisos proactivos (clima, documentos pendientes, reprogramaciones).
- Cola sin señal con envío diferido.
- Entrega de turno automática.
- El asistente se llama **Rito** (avatar elegido por el equipo: maestro de obra con casco, bigote y chaleco reflectante; `design/avatar/rito.png` y `rito-cara.png`).

## Capabilities

### New Capabilities
- `field-mobile-app`: experiencia del capataz en Android para recibir tareas, reportar avance y conversar con el agente.

### Modified Capabilities

## Impact

- Nuevo: `mobile/` (Expo, TypeScript, expo-router, expo-camera, expo-audio, expo-image-picker, expo-sqlite, supabase-js, almacenamiento local para la cola).
- Backend: usa `POST /reportes`, `GET /reportes/{id}/eventos` (SSE) y `GET /hoy` de `add-edp-review` y `add-schedule-gantt`.
- Distribución por APK (EAS Build o build local) para la demo.
