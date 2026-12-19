# Design

## Context

En el prototipo el canal era un chat tipo WhatsApp simulado en la web y Telegram para la demo. Ahora la app es el canal principal; WhatsApp queda como canal de producción a futuro.

## Goals / Non-Goals

**Goals:**
- Un reporte en menos de 30 segundos, usable con guantes y al sol.
- APK instalable en un Android real para la demo del domingo.

**Non-Goals:**
- iOS, modo offline completo (solo cola de envíos), videollamadas.

## Decisions

1. **Expo (React Native + TypeScript)**, justificado frente a Angular con Ionic o NativeScript en `docs/adr/0001-react-y-expo.md`: el equipo ya trabaja en React; Expo resuelve cámara, audio y build de APK sin Android Studio. Alternativa: Kotlin nativo (más lento para tres personas en un día), PWA (peor acceso a cámara/audio en segundo plano y menos "app").
2. **Supabase Auth en la app** con Google (flujo nativo recomendado por Supabase para Expo) y correo/clave. Si el cliente OAuth de Android no está listo a tiempo, la demo entra con correo y clave.
3. **Conversación como pantalla central**: el agente habla primero (aviso de clima, tarea siguiente). La pantalla Hoy resume y lleva a la conversación.
4. **Subida de evidencia**: la foto se comprime en el teléfono (lado mayor 1600 px, JPEG 80%), se sube a Storage con URL firmada y el reporte referencia la ruta. El audio se graba en AAC y el backend lo transcribe.
5. **Cola local** de reportes pendientes con reintento exponencial; cada reporte lleva un id generado en el teléfono para no duplicar.
6. **Streaming de la respuesta** del agente por SSE para mostrar sus pasos.

## Risks / Trade-offs

- [SHA-1 y cliente OAuth de Android demoran] → Hacerlo en la primera hora; plan B correo/clave.
- [Mala señal en el recinto del evento] → Cola local y datos de demo precargados.
- [La imagen de Rito pesa en teléfonos de gama baja] → Usar `rito-cara.png` reducida (128 px) en burbujas y la imagen completa solo en la bienvenida.
