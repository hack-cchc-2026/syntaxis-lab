// Genera los temas de Tailwind a partir de design/tokens.json (fuente única).
//   node scripts/tokens.mjs        (se puede correr desde cualquier carpeta)
// Salidas (se versionan para que web y app funcionen sin correr el script):
//   design/build/theme.css            -> web, Tailwind v4 (@theme, variables CSS)
//   design/build/nativewind-theme.cjs -> app, NativeWind v4 (theme.extend de Tailwind 3)
//   backend/app/edp/pdf/tokens.css    -> PDF del EDP (WeasyPrint, variables CSS en :root)
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";

const root = new URL("../", import.meta.url);
const tokens = JSON.parse(readFileSync(new URL("design/tokens.json", root), "utf8"));
const entries = (group) => Object.entries(group).filter(([k]) => !k.startsWith("$"));
const ext = (t, key) => t.$extensions?.[`edp.${key}`];
const family = (v) => v.map((f) => (/\s/.test(f) ? `"${f}"` : f)).join(", ");

// Web: Tailwind v4. Cada token queda como variable CSS (--color-primary, etc.)
// y como utilidad (bg-primary, text-ink, font-condensed, text-sm, rounded-md).
// "--color-*: initial" quita la paleta por defecto: solo existen nuestros colores.
const css = [
  "/* Generado por scripts/tokens.mjs desde design/tokens.json. No editar a mano. */",
  "@theme {",
  "  --color-*: initial;",
  ...entries(tokens.color).map(([k, t]) => `  --color-${k}: ${t.$value};`),
  ...entries(tokens.font)
    .filter(([, t]) => !ext(t, "mobileOnly"))
    .map(([k, t]) => `  --font-${k}: ${family(t.$value)};`),
  ...entries(tokens.text).flatMap(([k, t]) => [
    `  --text-${k}: ${t.$value};`,
    `  --text-${k}--line-height: ${tokens.leading[k].$value};`,
  ]),
  ...entries(tokens.radius).map(([k, t]) => `  --radius-${k}: ${t.$value};`),
  `  --spacing: ${tokens.spacing.base.$value};`,
  "}",
  "",
].join("\n");

// App: NativeWind v4 usa la configuración de Tailwind 3. En React Native cada
// peso de fuente es una familia distinta, por eso se usa el nombre de expo-font.
const theme = {
  colors: Object.fromEntries(entries(tokens.color).map(([k, t]) => [k, t.$value])),
  fontFamily: Object.fromEntries(
    entries(tokens.font).map(([k, t]) => [k, [ext(t, "mobile") ?? t.$value[0]]])
  ),
  fontSize: Object.fromEntries(
    entries(tokens.text).map(([k, t]) => [
      k,
      [ext(t, "mobile") ?? t.$value, { lineHeight: ext(t, "mobileLeading") ?? tokens.leading[k].$value }],
    ])
  ),
  borderRadius: Object.fromEntries(entries(tokens.radius).map(([k, t]) => [k, t.$value])),
};
const cjs =
  "// Generado por scripts/tokens.mjs desde design/tokens.json. No editar a mano.\n" +
  `module.exports = ${JSON.stringify(theme, null, 2)};\n`;

// PDF del EDP: WeasyPrint lee variables CSS; mismos nombres que en la web.
const pdf = [
  "/* Generado por scripts/tokens.mjs desde design/tokens.json. No editar a mano. */",
  ":root {",
  ...entries(tokens.color).map(([k, t]) => `  --color-${k}: ${t.$value};`),
  ...entries(tokens.font)
    .filter(([, t]) => !ext(t, "mobileOnly"))
    .map(([k, t]) => `  --font-${k}: ${family(t.$value)};`),
  ...entries(tokens.text).flatMap(([k, t]) => [
    `  --text-${k}: ${t.$value};`,
    `  --leading-${k}: ${tokens.leading[k].$value};`,
  ]),
  ...entries(tokens.radius).map(([k, t]) => `  --radius-${k}: ${t.$value};`),
  `  --spacing: ${tokens.spacing.base.$value};`,
  "}",
  "",
].join("\n");

mkdirSync(new URL("design/build/", root), { recursive: true });
writeFileSync(new URL("design/build/theme.css", root), css);
writeFileSync(new URL("design/build/nativewind-theme.cjs", root), cjs);
writeFileSync(new URL("backend/app/edp/pdf/tokens.css", root), pdf);
console.log("Temas generados en design/build/ y backend/app/edp/pdf/tokens.css");
