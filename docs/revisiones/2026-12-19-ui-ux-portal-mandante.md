# Revisión UI/UX: portal del mandante (19 dic 2026)

Change `add-edp-review`, tareas 3.3 y 3.4 (RF-EDP-06, RF-EDP-08). Revisor: subagente `revisor-ui-ux`, sobre `web/src/edp/PantallaEdp.tsx` y las capturas del flujo completo (mandante decide, devuelve, OT crea la revisión, mandante aprueba).

## Bloqueante (resuelto)

- El comentario de la decisión medía 36 px en escritorio: `sm:h-9` de `entrada` le ganaba a `h-auto`. Se agregó `sm:h-auto` aquí y en el comentario de oficina técnica. La prueba e2e mide el alto del campo.

## Importantes (resueltos)

- El comentario del mandante se mostraba firmado como "Oficina técnica:". Ahora se muestra tal cual, con el prefijo "Mandante:".
- En un EDP observado que ya tiene revisión ya no se ofrece "Crear revisión"; el aviso indica que se elija la revisión en el selector. Quien no puede crearla lee "Oficina técnica debe crear una revisión".
- La decisión guardada ya no usa `Aviso` (con `role="alert"`): es un bloque estático con el mismo chip de la tabla.
- El botón de cada partida mide 44 px en móvil.
- El botón del pie nombra la acción elegida ("Aprobar E-01", "Rechazar E-01") y la decisión va justo después de las cifras, antes del detalle por sub-etapa.

## Menores

Resueltos: radios con `border-line-strong`, tarjeta elegida resaltada y `accent-primary`; chip verde con ícono para "Aprobada" y ícono de alerta en las objetadas; "Tu decisión" para el mandante; un solo texto de ayuda; etiqueta del comentario según la decisión; textos de confirmación y de éxito; el aviso de la revisión creada se limpia al cambiar de EDP; título `h3` en la decisión; el mandante recibe `requiere_revision` en falso.

Pendientes: llevar el foco al aviso tras aprobar, devolver o crear la revisión, y la revisión a 390 px de la tabla de cinco columnas.

## Lo que está bien

Tokens de la dirección A sin hex ni valores arbitrarios; contrastes AA calculados; nada interno llega al mandante (ni en la pantalla ni en la API: sin estado, confianza, explicación, comentarios de OT, fotos, motivos ni riesgo de rechazo); el capataz no recibe el comentario del mandante por `/hoy`.
