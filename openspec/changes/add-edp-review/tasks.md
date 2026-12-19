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

- [ ] 2.1 `POST /reportes` (multipart, id idempotente) y `GET /hoy` por usuario y turno; pruebas
- [ ] 2.2 Agente con Claude (tool use, salida JSON validada): contexto, avance propuesto, confianza, evidencia faltante, causa y alternativas; modo simulado sin key; pruebas con reportes sintéticos
- [ ] 2.3 SSE `GET /reportes/{id}/eventos` con eventos paso/texto/resultado/error; verificar con curl
- [ ] 2.4 Transcripción de audio; verificar con un audio sintético
- [ ] 2.5 Filtro sin montos para el rol capataz; prueba que falla si aparece una cifra en pesos en respuestas a capataces

## 3. Revisión, PDF y mandante

- [ ] 3.1 Bandeja de revisión web (en la dirección elegida) con evidencia, explicación y acciones; validar en lote; verificar escenario "Revisión enfocada"
  - Hecho (19 dic): pantalla "Estado de pago" con bandeja "Por revisar", explicación del agente, validar / validar parcial / pedir respaldo / observar, validar en lote, volver a armar y envío con confirmación. Escenario "Revisión enfocada" verificado en Chrome (e2e: 4 partidas por revisar, el resto en lote). Revisión UI/UX en docs/revisiones/2026-12-19-ui-ux-estado-de-pago.md.
  - Falta: miniaturas de la evidencia (depende de 2.1); hoy muestra "Sin fotos en este reporte".
- [ ] 3.2 PDF del EDP con anexo fotográfico (WeasyPrint); verificar que se abre y coincide con los montos de la pantalla
- [ ] 3.3 Portal del mandante con decisiones por partida y aprobación total; verificar con usuario mandante sintético que no ve otros contratos
- [ ] 3.4 Memoria de observaciones del mandante y marca de riesgo en el siguiente EDP; prueba con el caso del protocolo

## 4. Demo

- [ ] 4.1 Guion de demo de 5 pasos (app capataz → bandeja OT → PDF → mandante → gerencia) ensayado de punta a punta con datos sintéticos
