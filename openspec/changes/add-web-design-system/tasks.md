# Tasks

## 1. Decisión y tokens

- [x] 1.1 Registrar la dirección elegida (A. Plano técnico) y la decisión de Tailwind en `docs/adr/0002-direccion-a-tailwind.md`
- [x] 1.2 `design/tokens.json` y `scripts/tokens.mjs` que generan `design/build/theme.css` (Tailwind v4) y `design/build/nativewind-theme.cjs`; verificado: compila con Tailwind v4.3.5 y no expone la paleta por defecto
- [x] 1.3 Conectar el tema en `web/src/index.css` y en `mobile/tailwind.config.js`, con fuentes IBM Plex (@fontsource en web, @expo-google-fonts en app); verificar escenario "Cambiar el color principal"

## 2. Componentes y shell

- [ ] 2.1 Componentes base (botón, campo con etiqueta y error, tabla, chip de estado, tarjeta, panel lateral, burbuja de chat) con foco visible (`outline-focus`, `outline-focus-inverse` sobre `nav`); página de muestra `/dev/componentes`
- [ ] 2.2 App shell con navegación por rol desde `GET /me` y selector de proyecto; verificar escenarios "Mandante" y "Cambiar de proyecto"
- [ ] 2.3 Asistente global con contexto de pantalla (streaming); verificar escenario "Preguntar desde la Gantt"
- [ ] 2.4 Pantallas faltantes en la dirección A (ingreso, mantenedores, BMP, usuarios y roles)
- [ ] 2.5 Aplicar los hallazgos de `docs/revisiones/2026-12-19-ui-ux-direccion-a.md` que tocan la web: bordes con `line-strong`, ruta crítica no solo por color, estados de vacío, carga y error, "Enviar al mandante" desactivado con partidas pendientes, códigos en `font-mono`, cifras con `tabular-nums`
- [ ] 2.6 Revisión de accesibilidad con axe y del agente `revisor-ui-ux` en las pantallas principales; corregir bloqueantes
