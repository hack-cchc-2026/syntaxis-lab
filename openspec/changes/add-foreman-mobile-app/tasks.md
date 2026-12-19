# Tasks

## 1. Base de la app

- [ ] 1.1 Crear `mobile/` con Expo SDK 58 + TypeScript + expo-router + NativeWind v4 y el tema de la dirección A (`design/build/nativewind-theme.cjs`, fuentes IBM Plex con expo-font); verificar que corre en un Android con Expo Go
- [ ] 1.2 Ingreso con correo y clave vía Supabase; verificar con usuario capataz sintético
- [ ] 1.3 Ingreso con Google (cliente OAuth Android con SHA-1); verificar en dispositivo real; documentar en `docs/setup-auth.md`
- [ ] 1.4 Build de APK (EAS o local) instalable; verificar instalación en un teléfono del equipo

## 2. Pantallas

- [ ] 2.1 Pantalla Hoy con tareas del turno desde `GET /hoy`; verificar escenario "Tarea con documento pendiente"
- [ ] 2.2 Conversación con mensajes, respuestas rápidas y burbujas del agente con pasos en streaming (SSE); verificar escenario "Foto y frase"
- [ ] 2.3 Cámara y galería con compresión y subida a Storage; verificar tamaño final < 600 KB
- [ ] 2.4 Grabación de audio y envío; verificar escenario "Audio"
- [ ] 2.5 Flujo "No pude avanzar" con selección de tarea alternativa; verificar escenario "Lluvia"
- [ ] 2.6 Revisar que ninguna pantalla ni respuesta del agente muestre montos al rol capataz; prueba automatizada sobre las respuestas de `/hoy` y del agente con usuario capataz

## 3. Robustez

- [ ] 3.1 Cola local con reintento e id idempotente; verificar en modo avión que no duplica
- [ ] 3.2 Avisos proactivos al abrir el turno (clima, documentos); verificar con pronóstico simulado
- [ ] 3.3 Revisión de accesibilidad (48 dp, contraste) con Accessibility Scanner; corregir hallazgos

## 5. Rito y revisión de UI/UX

- [ ] 5.1 Encabezado y burbujas con el avatar de Rito (`design/avatar/rito-cara.png` reducida) y la pose según el estado (saluda, piensa, celebra, lluvia, foto; ver `design/avatar/README.md`); ícono adaptativo en `app.json`; verificar escenario "Bienvenida del turno" (RF-MOV-12) y que la pose "celebra" nunca se asocie al EDP en la app
- [ ] 5.2 Aplicar la revisión `docs/revisiones/2026-12-19-ui-ux-direccion-a.md`: objetivos de 48 dp (barra inferior con `min-h-12 flex-1`), texto base 16 px, aviso sin señal con cola, estado "En cola / Enviado" en cada foto, progreso de Rito ("Revisando la foto…"); verificar escenario "Con guantes"
- [ ] 5.3 Pedir revisión al agente `revisor-ui-ux` antes de cerrar el change y resolver sus bloqueantes
