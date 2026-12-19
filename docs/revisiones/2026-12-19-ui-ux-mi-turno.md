# Revisión UI/UX: Mi turno del capataz y fotos como evidencia (19 dic 2026)

Dos revisiones del subagente `revisor-ui-ux`: la pantalla "Mi turno" (`web/src/terreno/PantallaTurno.tsx`, add-edp-review 2.1 a 2.3) y las miniaturas de las fotos del capataz en el panel del EDP (`web/src/ui/FotoEvidencia.tsx`, `web/src/edp/PantallaEdp.tsx`, add-edp-review 3.1). Tokens, contrastes y la regla de que el capataz no ve montos estaban bien en ambas.

## Bloqueantes resueltos

| # | Hallazgo | Arreglo |
|---|----------|---------|
| B1 | El agente solo procesaba el reporte mientras la pantalla escuchaba los eventos: si el capataz cerraba la app o perdía señal, el reporte quedaba sin respuesta | El reporte se procesa en segundo plano apenas se recibe (`app/agente/cola.py`); los eventos se leen de un búfer y se pueden volver a pedir. Si la respuesta no llegó, el reporte muestra "Pedir respuesta a Rito" |
| B2 | El mandante leía "Sin fotos en este reporte" en cada avance aunque hubiera fotos, y la respuesta del API le traía datos internos | La web muestra fotos o "Sin fotos" solo a quien revisa (`revision_edp: ver`). El API quita al mandante `avance_id`, `estado`, `confianza`, `explicacion`, `comentario`, `reporte_id` y `fotos`; pruebas en `test_mandante_no_ve_el_borrador_ni_lo_interno` y `test_oficina_tecnica_ve_las_fotos_del_reporte_en_el_edp` |

## Mejoras aplicadas

- El capataz entra directo a "Mi turno"; no hay un "Inicio" aparte. Texto base de 16 px para terreno.
- Tareas de la cuadrilla plegables con barra por sub-etapa: lista, en curso, pendiente y "en revisión de OT" con borde, no solo color. Resumen "N de M listas · X en revisión de OT" y "Sigue: …".
- La conversación es un `role="log"`; cada respuesta muestra los pasos del agente con spinner, los avances "88 % → 100 %", "Rito no está seguro: si puedes, manda otra foto" y la evidencia faltante con ícono.
- Redactor fijo abajo: aviso sin conexión, respuestas rápidas como chips, borrador guardado en el teléfono, botones "Sacar foto" y "Elegir de la galería", fotos comprimidas a 1600 px antes de subir, botón de quitar foto de 44 px y aviso cuando se pasan del máximo.
- Reintento sin duplicar: cada envío lleva un id propio y el API responde el mismo reporte.
- Miniaturas de evidencia: enlace para verla en grande (sello de fecha y lugar), texto alternativo "Foto 1 de 2 del reporte de IWP-113, 19-12-2026", lista con nombre accesible, estado de carga con pulso (sin animación si se pide menos movimiento) y aviso "Foto no disponible" con margen.

## Pendiente

- Prueba de pantalla con Vitest: la web todavía no tiene corredor de pruebas; hoy la cubre el recorrido en Chrome.
- Encabezado compacto en el teléfono para dejar más alto a la conversación.
- Foto en grande dentro de un diálogo propio, en vez de una pestaña nueva.
