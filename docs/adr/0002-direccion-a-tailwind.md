# ADR 0002: Dirección de diseño A (Plano técnico) con Tailwind y tokens editables

- **Estado:** aceptada
- **Fecha:** 19-12-2026
- **Relacionadas:** ADR 0001, change `add-web-design-system`, RF-UI-01, RNF-06

## Contexto

El lienzo de diseño tenía seis direcciones (A. Plano técnico, B. Sala de control, C. Amigo de obra, D. Señalética de obra, E. Bento, F. Mapa de obra). El equipo eligió la **A** y pidió poder modificar colores, tipografía y tamaños de letra sin reescribir componentes.

## Decisión

1. **Dirección A:** fondo claro, azul plano `#1F4FD1`, tinta navy `#0E1A2B`, amarillo de seguridad `#F2B400` solo para alertas, esquinas casi rectas, IBM Plex Sans para texto, Plex Sans Condensed para títulos, tablas y cifras, y Plex Mono para códigos (IWP-214).
2. **Tailwind v4 en la web y NativeWind en la app**, ambos alimentados por **un solo archivo de tokens**: `design/tokens.json` (formato W3C Design Tokens).
3. **Generador:** `node scripts/tokens.mjs` produce:
   - `design/build/theme.css`: bloque `@theme` de Tailwind v4. Cada token queda como variable CSS (`--color-primary`) y como clase (`bg-primary`, `text-ink`, `font-condensed`, `text-sm`, `rounded-md`).
   - `design/build/nativewind-theme.cjs`: `theme.extend` para NativeWind v4 (sintaxis de Tailwind 3). En React Native cada peso de fuente es una familia, por eso usa los nombres de `@expo-google-fonts`.
   Las salidas se versionan para que web y app funcionen sin correr el script.
4. **Nombres semánticos** (`primary`, `accent`, `ink`, `line`, `danger`, `success`), no nombres de color. Cambiar la paleta no obliga a tocar componentes.
5. **Componentes:** propios, sobre primitivas accesibles de Radix UI. Se permite partir de componentes de shadcn/ui (Tailwind v4 + Radix) reasignando sus variables a nuestros tokens. Íconos Lucide.
6. **Fuentes:** IBM Plex (licencia OFL). En la web con `@fontsource/ibm-plex-sans`, `@fontsource/ibm-plex-sans-condensed` e `@fontsource/ibm-plex-mono`; en la app con `@expo-google-fonts/ibm-plex-sans` (y sus variantes) y `expo-font`.

### Cómo cambiar el diseño

1. Edita `design/tokens.json`: por ejemplo `color.primary`, `font.sans` o `text.base`.
2. Corre `node scripts/tokens.mjs`.
3. La web y la app toman los valores nuevos al recompilar. En la web también se puede sobrescribir una variable en tiempo de ejecución (por ejemplo `--color-primary` con la marca de una constructora) sin recompilar.

Conexión en cada cliente:

```css
/* web/src/index.css */
@import "tailwindcss";
@import "../../design/build/theme.css";
```

```js
// mobile/tailwind.config.js
module.exports = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  presets: [require("nativewind/preset")],
  theme: { extend: require("../design/build/nativewind-theme.cjs") },
};
```

## Reglas que revisa el agente `revisor-ui-ux`

- Ningún hex, tamaño de fuente ni familia escrito a mano en componentes: siempre clases de los tokens. La paleta por defecto de Tailwind está desactivada.
- El texto sobre `accent` va en `ink`, nunca en blanco; `accent` nunca se usa como color de texto sobre fondo claro (para eso está `warning`, 5,54:1). `accent` es para alertas; la única acción con fondo `accent` es el botón de cámara de la app, por ser la acción principal en terreno.
- Bordes de campos y botones secundarios con `line-strong` (3,71:1, cumple WCAG 1.4.11); `line` y `line-soft` solo para divisores.
- Foco visible con `outline-focus`; sobre la barra lateral (`nav`) con `outline-focus-inverse`. No usar `all: unset` en botones.
- `ink-3` se oscureció de `#6C7F96` (4,11:1 sobre blanco, no cumple AA) a `#5A6B80` (5,46:1). `danger-soft` pasó a `#FDECEC` para que el texto `danger` encima llegue a 4,93:1.
- En la app el texto base es 16 px (nada bajo 14 px) y los objetivos táctiles miden al menos 48 dp. Los pesos de Plex en la app son familias aparte (`font-sans-semibold`, `font-sans-bold`, `font-condensed-bold`); en la web se usan `font-medium`, `font-semibold` y `font-bold`.
- La ruta crítica del Gantt no se distingue solo por color.

## Alternativas descartadas

- **CSS propio con variables, sin Tailwind:** cambia igual de fácil, pero el equipo avanza más lento sin utilidades.
- **MUI o Chakra:** cuesta llevarlos a la dirección A y pesan más; sus temas no sirven en la app nativa.
- **Escribir los valores en cada cliente:** web y app se desalinean al primer cambio.

## Verificación

- `design/build/theme.css` compila con Tailwind v4.3.5, genera las clases esperadas y no genera la paleta por defecto (`bg-blue-600` no produce estilos).
- Primera revisión del agente `revisor-ui-ux`: `docs/revisiones/2026-12-19-ui-ux-direccion-a.md` (sin bloqueantes; sus cambios de tokens ya están aplicados).
- Contrastes medidos: `primary` sobre blanco 6,78:1; `ink` sobre `accent` 9,41:1; `danger` 5,63:1; `success` 5,39:1; `ink-3` 5,46:1.
