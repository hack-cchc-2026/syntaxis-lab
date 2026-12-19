# ADR 0004: La demo se arma sobre Rito local

- Estado: aceptada
- Fecha: 2026-12-19

## Contexto

El 19 de diciembre, a un día de la demo del Hack CChC 2026, el sistema con Supabase, login, monorepo pnpm, app Expo y backend con base de datos (ramas `feature/*` mezcladas en `develop` hasta el PR #8, más `feature/portal-mandante` sin mezclar) todavía no corría completo de punta a punta. En paralelo existía un prototipo web autocontenido que sí mostraba el flujo completo: capataz con agente de terreno, oficina técnica, planificación, mandante, gerencia, war room y PDF del EDP.

## Decisión

- `develop` pasa a contener la demo **Rito**: ese prototipo con la dirección A, el avatar Rito y la regla de que el capataz nunca ve montos ni el estado de pago.
- Todo corre en local con `docker compose up --build`, sin base de datos ni login. La lógica de la demo vive en el navegador (`frontend/src/standalone/`); el backend FastAPI solo hace de puente a Claude (`/api/llm`, SSE) y guarda la clave en memoria.
- El sistema anterior queda completo en la rama `archivo/sistema-supabase` (copia de `develop` antes de este cambio). La rama `feature/portal-mandante` se conserva tal cual. No se borra historia.
- Los tokens siguen siendo la fuente única en `design/tokens.json`. `scripts/tokens.mjs` genera solo `design/build/theme.css` (Tailwind v4) y la web lo importa; se agregan los tokens que la demo necesitaba (`grid`, `field`, `warning-soft`, `serie-1`, `serie-2`).
- Los changes de OpenSpec del sistema anterior (`add-*`) quedan en la rama de archivo; `docs/PRD.md` y `docs/SRS.md` se mantienen como visión de producto.

## Consecuencias

- Se pierde, por ahora, la persistencia compartida y el login: cada navegador tiene su propia copia de la demo y "Reiniciar demo" la deja en el estado inicial.
- La regla del capataz se verifica con una prueba automática del flujo (`frontend/test/capataz-sin-montos.test.js`) en lugar de pruebas de API.
- Retomar el sistema anterior es posible desde `archivo/sistema-supabase`.
