# Syntaxis Lab: EDP 0 HH

Lee primero `docs/PRD.md` y `docs/SRS.md`. El trabajo se organiza con OpenSpec en `openspec/changes/`; usa los skills `openspec-*` de `.claude/skills/` para proponer, aplicar y archivar changes.

## Reglas

- Repositorio público: solo datos sintéticos. Nunca nombres, RUT, códigos ni montos reales de mandantes, contratos o personas. No escribas en commits, issues ni PR nombres de personas ni enlaces internos.
- Sin secretos en git. Las claves van en `.env` (está en `.gitignore`).
- El LLM interpreta; el código calcula. Ningún monto del EDP lo produce el modelo.
- El rol capataz no puede ver el estado de pago ni montos (RF-ROL-07, RF-MOV-11). Toda API o pantalla nueva debe respetarlo y tener prueba.
- Cada tarea referencia su RF del SRS y se marca en `tasks.md` del change al terminar.
- Textos de la app y documentación en español de Chile. Identificadores de código en español del dominio (partida, cuadrilla, avance, `armar_edp`), sin tildes ni ñ; las palabras técnicas sin traducción habitual quedan en inglés (`router`, `client`, `hook`). Ver ADR 0003.
- Interfaz: dirección A con tokens de `design/tokens.json` (nunca hex ni tamaños a mano en componentes). Antes de cerrar una tarea de UI, pide revisión al subagente `revisor-ui-ux` y resuelve sus bloqueantes.
- Decisiones de arquitectura en `docs/adr/`.

## Stack

FastAPI (Python 3.12, SQLAlchemy, Alembic) · Supabase (Postgres, Auth con Google y correo, Storage) · React + Vite + TypeScript + Tailwind v4 (SVAR React Gantt) · Expo SDK 58 (React Native, Android) + NativeWind · monorepo pnpm con `shared/` y `design/` · Claude Opus por SSE · WeasyPrint para PDF.
