# Revisión UI/UX: estado de pago y bandeja de revisión (19 dic 2026)

Revisión del subagente `revisor-ui-ux` sobre `web/src/edp/PantallaEdp.tsx` (add-edp-review 3.1) y las rutas del EDP. Veredicto inicial: requiere cambios (3 bloqueantes). Tokens, contrastes y la regla del capataz estaban bien.

## Bloqueantes resueltos

| # | Hallazgo | Arreglo |
|---|----------|---------|
| B1 | Los errores de una decisión quedaban detrás del panel modal (`inert`) y nadie los veía ni los anunciaba | La decisión devuelve el error al panel: si trae campo (`porcentaje`, `comentario`) se muestra junto a él con `aria-invalid`; si no, un aviso dentro del panel. Si sale bien, el panel se cierra y el aviso queda en la página. `required` en los campos obligatorios |
| B2 | "Enviar al mandante" congelaba el EDP con un clic y validaba avances sin decirlo | Confirmación "Enviar EDP N al mandante" que dice cuántos avances se validarán a nombre de quien envía y que para corregir habrá que crear una revisión |
| B3 | El mandante veía el borrador en revisión y lo interno de oficina técnica | API: para el mandante el EDP en revisión no existe (404 y fuera de las listas) y el detalle llega sin confianza del agente, comentarios de OT ni motivo de revisión; prueba `test_mandante_no_ve_el_borrador_ni_lo_interno`. Web: filtro, columna "Revisión", estado de cada avance, confianza, explicación y comentarios solo con `revision_edp: ver` |

## Mejoras aplicadas

- Botones con "Validando…", "Armando…", "Enviando…", "Guardando…" y spinner; `aria-busy` en la barra de acciones.
- "Validar el avance" y "Guardar otra decisión" van en el pie fijo del panel.
- El % parte vacío, con la ayuda "Entre 1 y 99"; "U otra decisión" pasa a "Otra decisión".
- La barra de acciones va bajo el resumen, en la columna izquierda: ya no queda el hueco junto a los totales.
- "Validar en lote (8)" pasa a "Validar 8 avances sobre el umbral".
- El filtro elegido lleva ícono de check y negrita, no solo color.
- UF al corte con 2 decimales; fechas sin cortes de línea.
- Estado vacío "Sin fotos en este reporte" en cada avance.

## Pendiente

- Miniaturas de la evidencia en el panel y en el PDF cuando existan los adjuntos (add-edp-review 2.1).
- Tras validar desde la bandeja la fila sale de "Por revisar" y el foco vuelve al inicio del documento; llevarlo a la fila siguiente.
