// Genera el tema de Tailwind a partir de design/tokens.json (fuente única).
//   node scripts/tokens.mjs        (se puede correr desde cualquier carpeta)
// Salida (se versiona para que la web compile sin correr el script):
//   design/build/theme.css -> web, Tailwind v4 (@theme static: cada token queda como variable CSS y como clase)
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";

const root = new URL("../", import.meta.url);
const tokens = JSON.parse(readFileSync(new URL("design/tokens.json", root), "utf8"));
const entries = (group) => Object.entries(group).filter(([k]) => !k.startsWith("$"));
const ext = (t, key) => t.$extensions?.[`edp.${key}`];
const family = (v) => v.map((f) => (/\s/.test(f) ? `"${f}"` : f)).join(", ");

// Cada token queda como variable CSS (--color-primary, etc.) y como utilidad
// (bg-primary, text-ink, font-condensed, text-sm, rounded-md). "static" emite todas las
// variables aunque ninguna clase las use, porque frontend/src/styles.css las lee con var().
// "--color-*: initial" quita la paleta por defecto: solo existen nuestros colores.
const css = [
  "/* Generado por scripts/tokens.mjs desde design/tokens.json. No editar a mano. */",
  "@theme static {",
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

mkdirSync(new URL("design/build/", root), { recursive: true });
writeFileSync(new URL("design/build/theme.css", root), css);
console.log("Tema generado en design/build/theme.css");
