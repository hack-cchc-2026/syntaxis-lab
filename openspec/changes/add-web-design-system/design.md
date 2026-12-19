# Design

## Context

El lienzo de diseño tuvo seis direcciones (privado del equipo; pide el enlace al líder del equipo). Se generó con apoyo de la skill UI UX Pro Max (nextlevelbuilder/ui-ux-pro-max-skill) y la skill frontend-design (anthropics/skills). El equipo eligió la A y pidió Tailwind para editar el diseño. La pregunta React o Angular se resolvió en `docs/adr/0001-react-y-expo.md`.

## Goals / Non-Goals

**Goals:**
- Un solo archivo de tokens como fuente de verdad para web y app.
- Cambiar un color, una fuente o un tamaño editando un token, sin tocar componentes.
- WCAG 2.2 AA en contraste y foco; objetivos táctiles de 48 dp en la app.

**Non-Goals:**
- Modo oscuro completo; biblioteca publicada.

## Decisions

1. **Tokens en `design/tokens.json`** (W3C Design Tokens) con nombres semánticos (`primary`, `accent`, `ink`, `line-strong`, `focus`, `warning`...). Alternativa: valores repetidos en cada cliente; se desalinean.
2. **Tailwind v4 en la web**: `scripts/tokens.mjs` genera un bloque `@theme` que expone cada token como variable CSS y clase, y quita la paleta por defecto (`--color-*: initial`) para que nadie use `bg-blue-600`.
3. **NativeWind v4 en la app** (estable; v5 sigue en RC): el mismo generador produce `theme.extend` con sintaxis de Tailwind 3, con nombres de fuente de expo-font por peso y texto base de 16 px.
4. **Componentes propios** sobre primitivas de Radix UI; se puede partir de shadcn/ui reasignando sus variables a nuestros tokens. Íconos Lucide, nunca emojis.
5. **El asistente IA** es un componente global (panel lateral en web; Rito en la app) que recibe el contexto de la pantalla.
6. **Revisión obligatoria** con el agente `revisor-ui-ux` antes de cerrar cada tarea de interfaz. Primera revisión: `docs/revisiones/2026-12-19-ui-ux-direccion-a.md`.

## Risks / Trade-offs

- [Dos sintaxis de Tailwind (v4 web, v3 en NativeWind v4)] → Un solo generador; migrar la app a NativeWind v5 cuando salga estable.
- [Valores arbitrarios en clases (`p-[7px]`)] → El revisor los marca; usar la escala de 4 px.
