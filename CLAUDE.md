# Syntaxis Lab: Rito, el estado de pago se arma solo

Lee primero `README.md` y `docs/adr/0004-demo-rito-local.md`. `docs/PRD.md` y `docs/SRS.md` describen el producto completo; la demo implementa un subconjunto y los RF siguen siendo la referencia de trazabilidad. El trabajo se organiza con OpenSpec en `openspec/changes/`; usa los skills `openspec-*` de `.claude/skills/` para proponer, aplicar y archivar changes.

## Reglas

- Repositorio público: solo datos sintéticos. Nunca nombres, RUT, códigos ni montos reales de mandantes, contratos o personas. No escribas en commits, issues ni PR nombres de personas ni enlaces internos.
- Sin secretos en git. Las claves van en `.env` (está en `.gitignore`) o en las variables del entorno de despliegue.
- El LLM interpreta; el código calcula. Ningún monto del EDP lo produce el modelo.
- El rol capataz no puede ver el estado de pago ni montos (RF-ROL-07, RF-MOV-11): ni en su pantalla, ni en las respuestas de Rito, ni en lo que se le pasa al modelo. Todo cambio en su flujo debe mantener verde `frontend/test/capataz-sin-montos.test.js`.
- Cada tarea referencia su RF del SRS y se marca en `tasks.md` del change al terminar.
- Textos de la app y documentación en español de Chile. Identificadores de código en español del dominio (partida, cuadrilla, avance), sin tildes ni ñ; las palabras técnicas sin traducción habitual quedan en inglés (`router`, `client`, `hook`). Ver ADR 0003.
- Interfaz: dirección A con tokens de `design/tokens.json` (nunca hex ni tamaños a mano en componentes nuevos). Tras cambiar tokens corre `node scripts/tokens.mjs` y versiona `design/build/theme.css`. Antes de cerrar una tarea de UI, pide revisión al subagente `revisor-ui-ux` y resuelve sus bloqueantes.
- Estilo web: sin punto y coma, comillas simples, 120 columnas (`prettier --no-semi --single-quote --print-width 120`).
- Decisiones de arquitectura en `docs/adr/`.

## Stack

React 18 + Vite + Tailwind v4 (JavaScript) en `frontend/`, con la lógica de la demo en el navegador (`frontend/src/standalone/`) · FastAPI (Python) en `backend/` como puente a Claude por SSE (`/api/llm`) y servidor de la app compilada · Docker Compose para correr todo en local · jsPDF para el PDF del EDP · Vitest y pytest.
