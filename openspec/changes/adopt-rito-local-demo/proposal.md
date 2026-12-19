# Adoptar la demo Rito local

## Why

A un día de la demo, el sistema con Supabase y login no corría completo de punta a punta, mientras el prototipo web autocontenido sí mostraba el flujo entero. Se decide presentar ese prototipo, rebautizado Rito, con la dirección A y la regla del capataz (ver `docs/adr/0004-demo-rito-local.md`).

## What Changes

- `develop` contiene la demo Rito: `frontend/` (React + Vite + Tailwind v4), `backend/` (FastAPI como puente a Claude por SSE), `samples/` y Docker Compose.
- **BREAKING**: se retiran de `develop` el monorepo pnpm (`web/`, `mobile/`, `shared/`), el backend con base de datos y `supabase/`. Quedan en la rama `archivo/sistema-supabase`.
- La web toma sus colores, fuentes y radios de `design/tokens.json` vía `design/build/theme.css`.
- El capataz no ve montos ni el estado de pago, y a Rito no se le pasan valores en pesos (RF-ROL-07, RF-MOV-11).
- CI nuevo: pytest del puente, prueba del capataz con Vitest, build de la web, tema al día y build de Docker.

## Impact

- Código: todo el árbol de la aplicación cambia.
- Fuera de alcance: persistencia compartida entre dispositivos, login y app Android nativa (se abordan en changes posteriores).
