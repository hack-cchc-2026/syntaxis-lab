# Revisión UI/UX: dirección A y tokens

- **Fecha:** 19-12-2026
- **Revisor:** agente `revisor-ui-ux` (`.claude/agents/revisor-ui-ux.md`)
- **Alcance:** `design/tokens.json`, temas generados, ADR 0002 y las tres maquetas de la dirección A del lienzo (revisión de OT, Gantt y app del capataz). Las maquetas están en el lienzo privado del equipo.
- **Veredicto:** aprobado con cambios. Sin bloqueantes.

## Bloqueantes

Ninguno. La maqueta de la app no muestra `$`, montos, precios, EDP, neto, bruto ni % de pago.

## Importantes

| # | Hallazgo | Arreglo | Estado |
|---|---|---|---|
| 1 | Bordes de campos y botones secundarios con 2,42:1 sobre blanco (WCAG 1.4.11 pide 3:1) | Token `line-strong` `#76869B` (3,71:1); usar `border-line-strong` | Token aplicado; usar en componentes |
| 2 | Foco `primary` sobre la barra lateral con 2,58:1; botones con `all: unset` sin foco | Tokens `focus` y `focus-inverse`; `focus-visible:outline-2 outline-offset-2 outline-focus`; no usar `all: unset` | Tokens aplicados; regla en ADR 0002 |
| 3 | Colores de la barra lateral y grises sin token | `nav-ink`, `nav-ink-2`, usar `ink-3`, `line-soft`, `primary-soft` | Aplicado |
| 4 | En la app `text-base` quedaba en 14 px | Base de la app 16 px con alto 24 px; nada bajo 14 px | Aplicado en el generador |
| 5 | Pesos 600 y 700 de Plex no cargados en la app (Android no los simula) | Familias `sans-semibold`, `sans-bold`, `condensed-bold`; en web, `font-semibold` y `font-bold` | Aplicado |
| 6 | Objetivos táctiles bajo 48 dp en la app (campos de 46, respuestas rápidas de 43, barra inferior de 17) | `h-12 min-w-12`; barra inferior `min-h-12 flex-1 items-center justify-center` con ícono Lucide | Tarea 5.2 de `add-foreman-mobile-app` |
| 7 | Faltan estados: sin señal y cola (RF-MOV-08), "En cola / Enviado", progreso del agente, "No pude avanzar"; en web, vacío, carga y error | Aviso `bg-accent-soft border-accent` con `WifiOff`: "Sin señal. 2 reportes en cola, se envían solos al volver la conexión"; Rito: "Revisando la foto…" | Tareas 5.2 (app) y 2.5 (web) |
| 8 | Ruta crítica del Gantt solo por color; la línea "Hoy" usa el mismo rojo | Trama o columna "Crítica" con ícono; línea de hoy `border-ink border-dashed` | Tarea 2.5 de `add-web-design-system` |

## Menores

- "Nueva tarea" en `accent` en el Gantt: pasar a `bg-surface text-ink`. La cámara de la app en `accent` queda como excepción documentada en el ADR 0002.
- `danger-soft` daba 4,30:1 con texto `danger`: cambiado a `#FDECEC` (4,93:1). **Aplicado.**
- Tokens faltantes `warning`, `ink-disabled`, `surface-disabled`, `on-primary` y unidad de espaciado. **Aplicado.**
- La paleta por defecto de Tailwind seguía disponible: ahora `--color-*: initial`. **Aplicado.**
- Tamaños fuera de escala (15, 17, 18, 22, 36 px) en maquetas: llevar a `text-lg`, `text-xl`, `text-3xl`.
- Códigos IWP y CWP en `font-mono`; encabezados y cifras en `font-condensed tabular-nums`, también la columna % del Gantt.
- Fechas del Gantt sin año en un rango que cruza 2027: usar "07-12-26" o el año en la cabecera.
- La maqueta de la app decía "jueves 19 de diciembre" (el 19-12-2026 es sábado); "85%" debe decir "85% avance".
- "Enviar al mandante" activo con 7 partidas pendientes: desactivar con "Revisa las 7 partidas pendientes".
- `scripts/tokens.mjs` fallaba fuera de la raíz: ahora resuelve rutas con `import.meta.url`. **Aplicado.**

## Lo que está bien

- Regla del capataz: el agente responde solo cantidad y % físico; el nombre visible de la app no debe incluir "EDP".
- Contrastes del ADR recalculados y correctos. Todo texto con tokens cumple AA; el par más bajo es `ink-3` sobre `primary-soft` (4,64:1).
- Formato CLP y cuentas correctos ($612,4 − $63,5 = $548,9; 70% de $15,9 = $11,1). La confianza del agente se indica con texto y no solo con color. El Gantt tiene alternativa con campos al arrastre (WCAG 2.5.7). Botones con verbos y `aria-label` en los de solo ícono.
