# Tasks

## 1. Motor de EDP

- [x] 1.1 Portar el motor de cálculo del prototipo (`engine.py`, `api.js`) a `app/edp/calculo.py`: p×q por sub-etapa, % pagable sin documento, retención, anticipo, reajuste UF; pruebas con casos de resultado conocido
  - Funciones puras sobre Decimal; cada EDP paga lo ganado al corte menos lo ya pagado, así el % retenido por falta de documento y el saldo de una validación parcial se pagan cuando corresponde. 13 pruebas en `tests/test_calculo_edp.py` (pesos con reajuste UF, contrato en UF, tope de amortización, redondeo, rangos).
- [x] 1.2 Modelos `edp`, `edp_linea`, `avance_propuesto`, `reporte`, `evidencia`, `causa_no_avance`; migraciones
  - Migración `0005` (más `indice_uf` y `contrato.uf_base`; `causa_no_avance` ya venía de add-master-data). Todas con RLS y sin privilegios para la API de datos. La clase de `evidencia` se llama `Adjunto` porque `Evidencia` ya es el enum de tipos exigidos por la BMP.
- [x] 1.3 Armado al corte (`POST /contratos/{id}/edp`) con versión de BMP congelada; prueba de inmutabilidad tras envío
  - `app/edp/armado.py` y `app/edp/rutas.py`: armar (vuelve a armar si sigue en revisión), ver, listar y `POST /edp/{id}/enviar`. Cada línea guarda la BMP usada, una copia de la partida y el detalle por IWP y sub-etapa; marca para revisión lo bajo el umbral, respaldos pedidos, documentos faltantes y sobre contrato. 8 pruebas en `tests/test_armado_edp.py`, incluidas inmutabilidad tras envío y capataz sin acceso.
  - La semilla (`app/seed_edp.py`) agrega UF ficticia, avances por IWP y los EDP 1 y 2 aprobados con el EDP 3 en revisión.

## 2. Agente de terreno

- [x] 2.1 `POST /reportes` (multipart, id idempotente) y `GET /hoy` por usuario y turno; pruebas
  - `POST /proyectos/{id}/reportes` (texto y hasta 4 fotos de 5 MB; el mismo `id_cliente` devuelve el mismo reporte), `GET /proyectos/{id}/hoy` (cuadrilla, turno y tareas sin precios) y `GET /evidencia/{id}`. Migración `0006` (causa y resultado del agente en el reporte). Pantalla "Mi turno" en la web, portada del capataz. Pruebas en `tests/test_agente.py`.
- [x] 2.2 Agente con Claude (tool use, salida JSON validada): contexto, avance propuesto, confianza, evidencia faltante, causa y alternativas; modo simulado sin key; pruebas con reportes sintéticos
  - `app/agente/`: contexto de la cuadrilla sin precios, Claude con salida estructurada por esquema JSON (Opus 5.5 no acepta forzar una herramienta), validación en código (no retrocede, no inventa IWP ni causas) y modo por reglas sin `ANTHROPIC_API_KEY`, que también responde si Claude falla. Probado con Claude simulado en las pruebas; con la key real falta probarlo en vivo.
- [x] 2.3 SSE `GET /reportes/{id}/eventos` con eventos paso/texto/resultado/error; verificar con curl
  - El reporte se procesa en segundo plano al recibirlo; los eventos salen de un búfer, con latidos cada 10 s, y se pueden volver a pedir. Verificado con curl contra el servidor local y en Chrome.
- [ ] 2.4 Transcripción de audio; verificar con un audio sintético
- [x] 2.5 Filtro sin montos para el rol capataz; prueba que falla si aparece una cifra en pesos en respuestas a capataces
  - El contexto que recibe el modelo no trae precios; la respuesta al capataz pasa por una lista blanca de campos y `sin_montos` borra frases con cifras de dinero o palabras de pago. Prueba `test_respuesta_al_capataz_nunca_trae_montos` con un modelo que intenta filtrar montos.

## 3. Revisión, PDF y mandante

- [x] 3.1 Bandeja de revisión web (en la dirección elegida) con evidencia, explicación y acciones; validar en lote; verificar escenario "Revisión enfocada"
  - Hecho (19 dic): pantalla "Estado de pago" con bandeja "Por revisar", explicación del agente, validar / validar parcial / pedir respaldo / observar, validar en lote, volver a armar y envío con confirmación. Escenario "Revisión enfocada" verificado en Chrome (e2e: 4 partidas por revisar, el resto en lote). Revisión UI/UX en docs/revisiones/2026-12-19-ui-ux-estado-de-pago.md.
  - Miniaturas de las fotos del capataz en el panel de cada avance, solo para quien revisa; el mandante no las recibe. Revisión UI/UX en docs/revisiones/2026-12-19-ui-ux-mi-turno.md.
- [x] 3.2 PDF del EDP con anexo fotográfico (WeasyPrint); verificar que se abre y coincide con los montos de la pantalla
  - `GET /edp/{id}/pdf` (`app/edp/pdf/`): resumen, detalle por partida, firmas y anexo con una foto por reporte de terreno; con los mismos permisos que ver el EDP (mandante solo el suyo y enviado, capataz nunca). Estilo con `tokens.css`, que genera `scripts/tokens.mjs`. Botón "Descargar PDF" en la web. La semilla agrega 8 reportes de diciembre con fotos sintéticas (`app/fotos_demo`). Verificado en Chrome: el líquido del PDF coincide con la pantalla para OT (borrador) y mandante. Revisión UI/UX en docs/revisiones/2026-12-19-ui-ux-pdf-edp.md.
- [x] 3.3 Portal del mandante con decisiones por partida y aprobación total; verificar con usuario mandante sintético que no ve otros contratos
  - `POST /edp/{id}/lineas/{linea}/mandante` (aprobar, observar, pedir respaldo o rechazar con comentario), `POST /edp/{id}/aprobar` y `POST /edp/{id}/devolver`, solo para el rol mandante y su empresa (otra empresa 404; OT, gerencia y capataz 403). El EDP devuelto queda observado y OT crea una revisión (`POST /edp/{id}/revision`, mismo corte): las partidas objetadas vuelven a la bandeja con el comentario del mandante. En la web: columna de decisión, panel con la decisión por partida, aprobar o devolver con confirmación y "Crear revisión" para OT. Pruebas en `tests/test_mandante_edp.py`; flujo completo verificado en Chrome. Revisión UI/UX en docs/revisiones/2026-12-19-ui-ux-portal-mandante.md.
- [x] 3.4 Memoria de observaciones del mandante y marca de riesgo en el siguiente EDP; prueba con el caso del protocolo
  - `app/edp/memoria.py`: al armar, las partidas con avances por decidir muestran primero lo que el mandante objetó (la misma partida en la revisión) y, si antes rechazó por un documento, "Riesgo de rechazo" en cada partida con documentos pendientes. Prueba `test_memoria_marca_riesgo_en_el_siguiente_edp`. La semilla deja en el EDP 2 un rechazo por protocolo corregido en la rev. 1, y el EDP 3 lo anticipa.

## 4. Demo

- [ ] 4.1 Guion de demo de 5 pasos (app capataz → bandeja OT → PDF → mandante → gerencia) ensayado de punta a punta con datos sintéticos
