# ADR 0001: React para la web y React Native con Expo para la app Android

- **Estado:** aceptada
- **Fecha:** 19-12-2026
- **Relacionadas:** ADR 0002 (dirección A con Tailwind), SRS 2.1

## Contexto

Necesitamos dos clientes sobre la misma API:

- **Web** para oficina técnica, planificación, gerencia, mandante y administración. Incluye Gantt editable, visor BIM, war room y mantenedores.
- **App Android** para el capataz, su "amigo de obra". Usa cámara, notas de voz, cola sin conexión y notificaciones, y se ocupa con guantes y al sol.

Somos tres personas, con un día de hackathon y luego continuidad. El prototipo validado (versiones 1 a 5) ya está escrito en React: agentes, motor AWP, curva S, planificación, what-if y BIM con three.js. El equipo eligió Tailwind para poder cambiar colores, tipografía y tamaños sin tocar componentes (ADR 0002).

La pregunta es React o Angular, pensando en tener web y app sin duplicar trabajo.

## Opciones consideradas

1. **React + Vite (web) y React Native con Expo (app).**
2. **Angular (web) e Ionic con Capacitor (app).** La misma interfaz web se empaqueta dentro de un WebView.
3. **Angular (web) y NativeScript (app).** Interfaz nativa escrita con Angular.
4. **React (web) y Capacitor (app).** La misma web empaquetada.

Flutter quedó fuera: suma un tercer lenguaje (Dart) y obliga a rehacer el prototipo.

## Evaluación

| Criterio | 1. React + Expo | 2. Angular + Ionic/Capacitor | 3. Angular + NativeScript |
|---|---|---|---|
| Reusar el prototipo (React) | Se migra la lógica y los componentes web | Hay que reescribirlo | Hay que reescribirlo |
| Código compartido entre web y app | Tipos, cliente de la API, validaciones, permisos, formatos y tokens. La interfaz se escribe dos veces | Máximo: la misma interfaz | Servicios sí; la interfaz aparte |
| Experiencia en terreno (cámara, audio, cola sin conexión, notificaciones) | Nativa, con módulos de Expo (cámara, audio, SQLite, notificaciones) | Buena vía plugins, pero la interfaz corre en WebView: scroll, teclado y fluidez peores en teléfonos de gama baja | Nativa, con una comunidad más chica |
| Mismo Tailwind en web y app | Tailwind v4 en la web y NativeWind en la app, desde un solo `tokens.json` | Tailwind directo, porque es web | Soporte limitado |
| Gantt editable | SVAR React Gantt, edición MIT (existe para React, Svelte y Vue; no para Angular) | Otro componente: DHTMLX (GPL o pagado) u opciones comerciales | Igual que la opción 2 |
| Generar el APK | EAS Build en la nube o `expo prebuild`, sin Android Studio | Android SDK y Gradle locales | Android SDK local |
| Velocidad del equipo con asistentes de IA | Mayor volumen de ejemplos y librerías | Bueno | Menor |

La opción 4 compartiría toda la interfaz, pero arrastra las mismas limitaciones de WebView que la opción 2 justo en la pantalla más exigente, la del capataz.

## Decisión

Usamos **React** en la web y **React Native con Expo** en la app Android, en un monorepo con pnpm workspaces:

```
backend/   FastAPI (Python)
web/       React 19 + Vite + TypeScript + Tailwind v4
mobile/    Expo SDK 58 + TypeScript + expo-router + NativeWind
shared/    TypeScript compartido: tipos generados desde el OpenAPI de FastAPI, cliente de la API,
           esquemas Zod, roles y permisos, formatos (CLP, fechas)
design/    tokens.json y temas generados (ADR 0002)
supabase/  migraciones y semillas sintéticas
```

- TanStack Query para leer datos en web y app, con los mismos hooks desde `shared/`.
- Expo SDK 58, la versión estable (15-10-2026), trae React Native 0.88. El SDK 59 sigue en beta.
- NativeWind v4 en la app porque es la línea estable. NativeWind v5, que usa Tailwind v4, va en `5.0.0-rc.2` (30-11-2026); se migra cuando salga estable. Por eso el generador de tokens produce dos salidas desde el mismo archivo.

## Consecuencias

**A favor**
- Se aprovecha el prototipo y el equipo trabaja en un solo lenguaje (TypeScript) en ambos clientes.
- La regla "el capataz no ve montos" vive una sola vez en `shared/` (roles y permisos) y en la API.
- Web y app comparten tokens, así que un cambio de color o tipografía se ve en ambos.

**En contra y mitigación**
- La interfaz se escribe dos veces (DOM y nativa). La app del capataz tiene pocas pantallas (inicio, reportar, foto/voz, avance, cola sin conexión), así que el costo es acotado.
- Expo con pnpm en monorepo requiere seguir la guía de monorepos de Expo. Si Metro no resuelve dependencias, usar `node-linker=hoisted` en `.npmrc`.
- Si el APK no está listo para la demo, el flujo del capataz funciona en Chrome móvil (web responsive) y por el bot de Telegram ya previsto.

**Cuándo convendría Angular:** si el equipo tuviera experiencia fuerte en Angular y ninguna en React, o si la app fuera solo una vista web con poco uso de cámara y modo sin conexión. En ese caso, Ionic con Capacitor reusaría toda la interfaz.

## Fuentes

- [Expo SDK 58, changelog](https://expo.dev/changelog/sdk-58)
- [NativeWind 5.0: plan de lanzamiento y estado de la RC](https://github.com/nativewind/nativewind/discussions/1818)
- [NativeWind v5: migración desde v4](https://www.nativewind.dev/v5/guides/migrate-from-v4)
- [SVAR Gantt (React, Svelte y Vue)](https://svar.dev/)
- [Ionic: cómo elegir el enfoque móvil](https://ionic.io/resources/articles/choosing-the-right-mobile-approach)
- [Tailwind CSS: variables de tema](https://tailwindcss.com/docs/theme)
