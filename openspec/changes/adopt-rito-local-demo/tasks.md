# Tasks

## 1. Base

- [x] 1.1 Respaldar `develop` en la rama `archivo/sistema-supabase` antes del cambio; verificar con `git ls-remote origin archivo/sistema-supabase`
- [x] 1.2 Reemplazar la aplicación por la demo Rito (`frontend/`, `backend/`, `samples/`, Docker); verificar con `docker compose up --build` y abrir http://localhost:8000

## 2. Diseño y Rito

- [x] 2.1 Tema desde `design/tokens.json` (RF-UI-01): `node scripts/tokens.mjs` genera `design/build/theme.css` y `frontend/src/index.css` lo importa; CI falla si el tema generado no está al día
- [x] 2.2 Avatar Rito con poses en el chat del capataz y en su panel; verificar en la vista Capataz

## 3. Regla del capataz

- [x] 3.1 El capataz no ve montos ni el estado de pago en su chat, tarjetas ni sugerencias, y a Rito no se le pasa `valor_pendiente` (RF-ROL-07, RF-MOV-11); verificar con `npm test` en `frontend/`

## 4. Puente a Claude

- [x] 4.1 Pruebas del puente: `/api/settings` nunca devuelve la clave, esfuerzo inválido da 400, `/api/llm` sin clave da 400 y el servidor no expone archivos fuera de la app; verificar con `pytest` en `backend/`
