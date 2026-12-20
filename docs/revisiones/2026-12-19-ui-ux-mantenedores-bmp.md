# Revisión UI/UX: mantenedores y editor de BMP (19 dic 2026)

Revisión del subagente `revisor-ui-ux` sobre las pantallas de add-master-data (tareas 3.1 a 3.3) y el app shell. Veredicto inicial: requiere cambios (4 bloqueantes). La regla del capataz se cumplía en lo esencial.

## Bloqueantes resueltos

| # | Hallazgo | Arreglo |
|---|----------|---------|
| B1 | El panel lateral no era modal: el foco se iba detrás del panel, se perdía al cerrar y Esc en la confirmación cerraba también el panel | `PanelLateral` se monta sobre el body con fondo, `aria-modal` e `inert` en el resto de la app; al cerrar devuelve el foco; Esc en `Confirmar` solo cierra la confirmación |
| B2 | El modo solo lectura era ilegible (gris sobre gris, 2,59:1; textos cortados) | Mandante, gerencia y versiones antiguas leen la BMP como tabla de texto (`VistaBmp`); en los mantenedores los campos de solo lectura son texto enfocable con `text-ink` |
| B3 | Los campos obligatorios no se anunciaban | `aria-required` en `Campo` y nota "Los campos con * son obligatorios." |
| B4 | El RUT de ejemplo podía ser real | Ejemplo 11.111.111-1 y RUT de la semilla con dígitos repetidos (77.777.777-7, 88.888.888-8, 99.999.999-9, 66.666.666-6) |

También se resolvió I1: si el rol no tiene una sección, la web dice "Esta sección no está disponible para tu rol." sin nombrarla, y el título de la pestaña no la menciona. Y parte de I3, I4 y menores: cifras con `font-condensed tabular-nums`, números como texto con teclado decimal (acepta "1.850.000" y "12,5"), códigos sin cortes de línea, botón de eliminar en rojo con "Eliminando…", "Aplicar plantilla" y "% sin documento".

## Mejoras pendientes

- I2: el mandante ve las partidas de todo el proyecto; filtrar por sus contratos (RF-ROL-05) en `GET /proyectos/{id}/bmp`.
- I5: el editor de BMP necesita scroll horizontal; pasar cada sub-etapa a dos líneas y la lista de partidas a `select` en pantallas medianas.
- I6: aplicar plantilla debería pedir confirmación.
- I7: mover el foco al primer error tras un 422 y asociar los errores de cada fila de la BMP a su campo.
- I8: `useVarias` ignora errores de las listas de referencia.
- I9: bordes del selector de proyecto y "Cerrar sesión" con `line-strong` sobre `nav`.
- Prueba de pantalla del Shell con rol capataz (vitest + Testing Library) y mantenedores de proyectos y personas (RF-MAN-02, RF-MAN-06).
- Unificar formato de fechas y porcentajes en `shared/`.
