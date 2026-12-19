# Tasks

## 1. Motor de EDP

- [x] 1.1 Portar el motor de cálculo del prototipo (`engine.py`, `api.js`) a `app/edp/calculo.py`: p×q por sub-etapa, % pagable sin documento, retención, anticipo, reajuste UF; pruebas con casos de resultado conocido
  - Funciones puras sobre Decimal; cada EDP paga lo ganado al corte menos lo ya pagado, así el % retenido por falta de documento y el saldo de una validación parcial se pagan cuando corresponde. 13 pruebas en `tests/test_calculo_edp.py` (pesos con reajuste UF, contrato en UF, tope de amortización, redondeo, rangos).
- [ ] 1.2 Modelos `edp`, `edp_linea`, `avance_propuesto`, `reporte`, `evidencia`, `causa_no_avance`; migraciones
- [ ] 1.3 Armado al corte (`POST /contratos/{id}/edp`) con versión de BMP congelada; prueba de inmutabilidad tras envío

## 2. Agente de terreno

- [ ] 2.1 `POST /reportes` (multipart, id idempotente) y `GET /hoy` por usuario y turno; pruebas
- [ ] 2.2 Agente con Claude (tool use, salida JSON validada): contexto, avance propuesto, confianza, evidencia faltante, causa y alternativas; modo simulado sin key; pruebas con reportes sintéticos
- [ ] 2.3 SSE `GET /reportes/{id}/eventos` con eventos paso/texto/resultado/error; verificar con curl
- [ ] 2.4 Transcripción de audio; verificar con un audio sintético
- [ ] 2.5 Filtro sin montos para el rol capataz; prueba que falla si aparece una cifra en pesos en respuestas a capataces

## 3. Revisión, PDF y mandante

- [ ] 3.1 Bandeja de revisión web (en la dirección elegida) con evidencia, explicación y acciones; validar en lote; verificar escenario "Revisión enfocada"
- [ ] 3.2 PDF del EDP con anexo fotográfico (WeasyPrint); verificar que se abre y coincide con los montos de la pantalla
- [ ] 3.3 Portal del mandante con decisiones por partida y aprobación total; verificar con usuario mandante sintético que no ve otros contratos
- [ ] 3.4 Memoria de observaciones del mandante y marca de riesgo en el siguiente EDP; prueba con el caso del protocolo

## 4. Demo

- [ ] 4.1 Guion de demo de 5 pasos (app capataz → bandeja OT → PDF → mandante → gerencia) ensayado de punta a punta con datos sintéticos
