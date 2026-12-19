# Proposal

## Why

El equipo calificó la interfaz del prototipo como poco amigable. Antes de construir pantallas en paralelo, el equipo necesita una sola dirección visual con tokens y componentes compartidos, para que web y app se vean como un solo producto, y quiere poder cambiar colores, tipografía y tamaños sin reescribir componentes.

## What Changes

- Dirección elegida (19-12-2026): **A. Plano técnico** (ver `docs/adr/0002-direccion-a-tailwind.md`).
- Tokens de diseño en `design/tokens.json` (color, tipografía, tamaños, alto de línea, radios, espaciado), compartidos por web y app. Generador `scripts/tokens.mjs` que produce el tema de Tailwind v4 (web) y de NativeWind (app). Ya creados en este change.
- Componentes base: botones, campos, tablas, chips de estado, tarjetas, panel lateral, burbujas de chat, asistente IA.
- App shell web: navegación por rol, selector de proyecto, asistente accesible desde toda la web.
- Pantallas que faltan en el lienzo, en la dirección A: ingreso, mantenedores, BMP, usuarios y roles.
- Agente revisor de UI/UX (`.claude/agents/revisor-ui-ux.md`) que revisa cada pantalla antes de cerrarla.

## Capabilities

### New Capabilities
- `web-app-shell`: navegación por rol, selector de proyecto, asistente global, tokens editables y reglas de accesibilidad de la web.

### Modified Capabilities

## Impact

- Nuevo: `design/` (tokens, temas generados, avatar de Rito), `web/src/components/` (componentes base).
- `web/src/index.css` importa `design/build/theme.css`; `mobile/tailwind.config.js` extiende `design/build/nativewind-theme.cjs`.
- Lo usan todas las pantallas de los demás changes.

## Out of scope

- Modo oscuro completo (solo el war room puede usar fondo `nav`).
- Biblioteca de componentes publicada en npm.
