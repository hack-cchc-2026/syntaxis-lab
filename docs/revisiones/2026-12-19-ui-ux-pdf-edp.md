# Revisión UI/UX: PDF del estado de pago (19 dic 2026)

Revisión del subagente `revisor-ui-ux` sobre el PDF del EDP (`backend/app/edp/pdf/`, add-edp-review 3.2) y el botón de descarga en `web/src/edp/PantallaEdp.tsx`. Veredicto inicial: requiere cambios (1 bloqueante). Tokens, contrastes y la ausencia de datos internos de oficina técnica estaban bien.

## Bloqueante resuelto

| # | Hallazgo | Arreglo |
|---|----------|---------|
| B1 | La fila "Total" se repetía al pie de cada página del detalle: en la página 1 se leía como la suma de solo esas partidas | `.partidas tfoot { display: table-row-group; }`: el total sale una sola vez, al final. El recorrido en Chrome lo comprueba en el texto del PDF |

## Mejoras aplicadas

- Borrador: "Borrador, sin validez para pago" en el encabezado de todas las páginas, y sin líneas de firma mientras está en revisión.
- IBM Plex Sans Condensed 400 para las cifras: el énfasis de "Del período" y "Monto del período" (700) vuelve a notarse.
- Portada en grilla: sin el hueco entre los datos del contrato y el detalle.
- Pie de foto sin la cuadrilla: "Reportado el dd-mm-aaaa hh:mm" y los avances que respalda.
- Códigos (partida, IWP) en Plex Mono también en notas y anexo; encabezado "Partida" en Condensed como el resto.
- Notas de documento faltante en tono formal: "quedan pendientes de pago hasta recibirlo".
- RUT con puntos en su propia línea; firmas con "Nombre, firma y fecha"; "bases de medición y pago (BMP)" en el pie.
- Espaciado con `calc(var(--spacing) * n)`; PDF con etiquetas (`pdf_tags`) para lectores de pantalla.
- La web descarga con el nombre que da la API (`EDP-3-CT-PCS-001.pdf`), así no se pisan los de distintos contratos.

## Pendiente

- Unidad "m2" como "m²" en el dato maestro de la partida.
- Nombre de la constructora en la firma, cuando el proyecto tenga su empresa constructora enlazada.
