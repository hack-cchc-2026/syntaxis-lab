# Rito: el estado de pago se arma solo

Prototipo para Hack CChC 2026. Idea central: **confeccionar un estado de pago (EDP) cuesta 0 horas hombre; las personas solo revisan.**
Rito es el amigo de obra del capataz: recibe fotos y frases por chat, marca el avance y arma el EDP sin planillas.
Obra sintética de montaje industrial (Planta Concentradora Sur, ficticia). Todos los datos son inventados.

## Cómo correrlo (todo local, con Docker)

```bash
docker compose up --build
```

Abre http://localhost:8000. Funciona sin internet una vez construida la imagen (las tipografías van incluidas).
Abajo a la izquierda, el botón de la IA (dice "IA simulada" mientras no hay key): eliges modelo (Opus 5.5 por defecto, Sonnet 5.5, Haiku 5.5 u otro id), esfuerzo (low a max) y pegas la API key de Anthropic.

Sobre la API key:
- Se ingresa en el panel y queda **solo en la memoria del servidor** mientras corre. No se escribe en disco ni vuelve al navegador.
- Alternativa: copia `.env.example` como `.env` y pon ahí la key. `.env` está en `.gitignore` y `.dockerignore`, así que no se versiona ni entra a la imagen.
- Sin key, todo funciona en **modo simulado** (reglas fijas), útil para ensayar sin gastar.

Sin Docker: `pip install -r backend/requirements.txt`, luego `cd frontend && npm install && npm run build`, y desde `backend/`: `uvicorn app.main:app --port 8000`.
Para desarrollar el frontend con recarga: `npm run dev` en `frontend/` (puerto 5173, usa el backend en 8000).

## Diseño: dirección A "Plano técnico" con Tailwind

- **Tokens editables en un solo archivo: `design/tokens.json`** (colores, tipografías IBM Plex Sans y Plex Sans Condensed, tamaños y radios). Después de editarlo corre `node scripts/tokens.mjs`: genera `design/build/theme.css`, el tema de Tailwind 4. Cada token queda como clase (`bg-primary`, `text-ink-2`, `font-condensed`, `rounded-md`) y como variable CSS que usa `frontend/src/styles.css`.
- `frontend/src/index.css` ordena las capas: tema y utilidades de Tailwind, tipografías locales (@fontsource), el tema generado y los estilos de la app.
- Barra lateral oscura con los roles, encabezados con grilla de plano, botones casi rectos, azul `primary` para acciones y amarillo casco `accent` para destacados. Detalle en `docs/adr/0002-direccion-a-tailwind.md`.

## Rito y los permisos del capataz

- Rito aparece en el chat del capataz con una pose según el momento: saluda (inicio de turno), piensa (mientras la IA revisa), celebra (tarea cerrada), lluvia (no se avanzó por clima) y pide foto (falta evidencia). Imágenes en `frontend/src/assets/rito/`, lógica en `frontend/src/rito.js`.
- **El capataz nunca ve montos ni el estado de pago.** Su vista y las respuestas del agente hablan solo de avance, tareas, evidencia y metas del turno. El prompt del agente de terreno lo prohíbe y a la IA no se le pasan los valores de las tareas en esa conversación. Los montos los ven oficina técnica, mandante y gerencia.

## Qué muestra (una vista por rol)

| Rol | Qué hace |
|---|---|
| Capataz | Chat con Rito, tipo WhatsApp, por cuadrilla y turno, con "Tareas de hoy", respuestas rápidas, fotos, adjuntos y notas de voz. Foto + frase: Rito marca la tarea y sube el avance (sin mostrar montos). Si dice que no pudo avanzar (lluvia, materiales, planos), registra la causa y **propone de inmediato 2 o 3 tareas alternativas** (bajo techo si es clima, o documentos pendientes que liberan cobros). Entrega de turno automática. |
| Oficina técnica | Modelo BIM de ejemplo (three.js) enlazado al árbol AWP: al pasar por un CWA, CWP o IWP se aísla en 3D, coloreado por avance. Bandeja con lo único que necesita una persona: validar o rechazar avances, causas de no avance, alertas del agente financiero. EDP calculado (p × q con BMP, retención, anticipo, reajuste UF, retenciones por documentos), "Revisar con IA" y **carpeta del EDP en .zip** (PDF del EDP con su índice, documentos que exige la BMP, documentos de cumplimiento y fotos de terreno), que se habilita solo cuando la validación no tiene bloqueos. |
| Mandante | El EDP como documento, partida por partida: aprobar, observar, pedir respaldo o rechazar. Descarga de la carpeta del EDP (.zip) o solo del PDF. |
| Planificación | Programa Primavera P6 (PBC) a nivel 4, una actividad por IWP, bajado a steps con las sub-etapas de la BMP (SUM/PRE/CON/ENT, % físico y % pago). Importa un `.xer` (trae uno de ejemplo), muestra nuevas actividades y cambios de fecha y los aplica; exporta el `.xer` con los cambios. Programa trisemanal con restricciones y PPC, revisado por IA. Tareas nuevas desde el sistema o desde el chat del capataz, con aprobación de oficina técnica; quedan fuera del PBC hasta que el mandante las autorice. BMP estándar y contrato ficticio. |
| Ficha del proyecto (clic en el nombre arriba) | Datos del contrato, dirección y ubicación, plano esquemático de la faena, dotación por cuadrilla y turno e indirectos, organigrama de terreno. |
| War room | Indicadores de plazo (avance, SPI, término proyectado, PPC), costo (CPI, EAC, factor de rendimiento), recursos, seguridad (IF, IG, días sin accidentes), calidad, ingeniería y comercial, con estado y tendencias semanales. |
| Gerencia | KPIs, curva S, impacto en pesos del atraso, resumen de las 7:30 y chat con Rito en **streaming** con preguntas de seguimiento sugeridas. |

Mientras la IA trabaja, un panel muestra cada paso ("Identifiqué al capataz", "Cargué 10 tareas", "Claude está escribiendo… 300 caracteres") y el texto aparece de a poco.

Regla de diseño: **el LLM interpreta, el código calcula.** Ningún monto sale del modelo.

## Guion sugerido de demo (5 pasos, está en la misma pantalla)

La semilla trae toda la documentación completa; lo único que frena el EDP es el avance físico de una tarea simple: la instalación de luminarias de techo de la sala eléctrica (partida EL-02, se paga como hito).

1. Capataz: elige a Ana Muñoz (piping y eléctrico), saca una foto de las luminarias y escribe "terminamos la instalación de luminarias del techo". Rito la marca al 100%.
2. Escribe "No pudimos avanzar hoy por lluvia": el agente registra la causa y propone tareas; elige una.
3. Oficina técnica: la validación del EDP pasa de "Falta avance físico" a "EDP listo para emitir"; descarga la carpeta (.zip) con el PDF y la documentación.
4. Mandante: aprueba, observa una partida y descarga la carpeta del EDP.
5. Gerencia: "¿Cuánto facturamos este mes y cuánto ahorramos en factoring?".

El botón "Reiniciar demo" de la barra lateral vuelve todo al inicio.

Avisos al supervisor: en la web, el botón **Activar avisos** de la barra lateral hace que suene, vibre y llegue una notificación cada vez que entra algo a la bandeja de oficina técnica (el navegador pide permiso la primera vez). La pestaña también muestra cuántas cosas hay por revisar. Tras recargar la página hay que volver a tocarlo para que suene.

Oficina técnica en pestañas: **Por revisar** (primero los avances por validar, luego lo que devolvió u observó el mandante, documentos sin respuesta, tareas sin avance, tareas nuevas y alertas), **Validación del EDP**, **Mandante** y **Avance y BIM**.

Lo que dice el mandante: cuando pide más respaldo o rechaza una partida, queda en la bandeja de oficina técnica, que decide: se lo pide al capataz (Rito le escribe y hace seguimiento) o lo resuelve y reenvía la partida con su respuesta. Cada comentario del mandante, también una aprobación con observación, queda como lección en la pestaña **Mandante**; el agente financiero la usa al revisar el EDP y avisa antes del corte.

Fotos en el BIM: cada foto que manda un capataz queda en el IWP de su tarea. En **Avance y BIM** los IWP con fotos llevan un ícono de cámara en el árbol y un alfiler en el modelo; al hacer clic en uno se ven sus fotos.

### Demo 2: faltan documentos

En la barra lateral, **Escenario de la demo** cambia a "Demo 2: faltan documentos" (o abre la web con `?demo=documentos`; en el teléfono, elige a Pedro Soto). Ahí todo el avance físico está completo y faltan dos documentos de Pedro Soto que exige la BMP. Rito trata de conseguirlos solo:

1. Oficina técnica: "Conseguir con Rito". Rito busca primero en lo que ya llegó (encuentra el protocolo de torque en una foto que Pedro ya había mandado y lo deja anotado) y le pide el protocolo topográfico a Pedro, a cualquier hora, con un borrador prellenado para firmar.
2. Capataz: le llega un aviso al teléfono (en la APK pide permiso de notificaciones la primera vez). En el mensaje de Rito toca "Mandar foto o PDF"; Rito revisa que sea el documento pedido y que esté firmado, y cierra el pedido.
3. Si nadie responde, Rito recuerda a los 2 minutos y a los 4 escala: lo deja en la bandeja de oficina técnica ("Hacer seguimiento ahora" lo adelanta).
4. Con el último documento, la validación pasa a "EDP listo para emitir" y se descarga la carpeta .zip.

## Publicar en Vercel (web instalable)

El repositorio trae `vercel.json`: compila `frontend/` y publica `api/llm.js` y `api/settings.js` como funciones (el mismo puente a Claude del backend Python, sin estado).

1. En Vercel, **Add New → Project** e importa este repositorio. No hay que cambiar nada de build: lo toma de `vercel.json`.
2. En **Settings → Environment Variables** agrega `ANTHROPIC_API_KEY` y vuelve a desplegar. Sin la clave, la demo corre en modo simulado.
3. Abre la URL en el teléfono y usa **Agregar a la pantalla de inicio**: queda instalada como app (PWA).

La clave vive solo en Vercel; el panel de IA de la versión publicada no acepta claves. Cualquiera con el enlace usa esa clave, así que conviene ponerle un límite de gasto en la consola de Anthropic.

## Adjuntos y notas de voz

En el chat del capataz y en "Pregúntale a Rito" se pueden adjuntar fotos, videos, PDF y planillas (.xlsx o .csv), y grabar notas de voz. Claude lee fotos y PDF, pero no escucha audio ni ve video: el video se manda como 4 cuadros, la planilla se convierte a texto en el navegador y la nota de voz se transcribe en el teléfono (dictado de Chrome en la web; reconocedor de voz del sistema en la APK). La versión publicada en Vercel acepta hasta 4,5 MB por mensaje.

## Validación del EDP y avances en vivo

En Oficina técnica, el panel **Validación del EDP** lo arma el código, no el modelo: revisa por partida precio × cantidad, que cuadre con el avance de las tareas, el acumulado contra lo contratado, la evidencia y los documentos que exige la BMP, y en el total el reajuste, las retenciones, el anticipo y los documentos del mandante. Cada partida queda lista, observada o bloqueada. Los documentos que faltan se piden a las cuadrillas (Rito les escribe sin montos) o se cargan ahí mismo; Rito revisa que correspondan y estén firmados.

Lo que reporta el capataz aparece en vivo en la web. Entre pestañas del mismo equipo funciona siempre; entre el teléfono y otro computador usa Supabase Realtime (Broadcast, sin tablas). Para activarlo, agrega en Vercel `SUPABASE_URL` y `SUPABASE_PUBLISHABLE_KEY` (la clave pública `sb_publishable_…`; la clave secreta nunca se usa) y vuelve a desplegar. Todos los que abren la misma sala comparten la obra; la sala por defecto es `obra-demo` y se cambia con `?sala=otra`. Cuando está conectado, el encabezado muestra **En vivo**. El mensaje del capataz sale apenas lo manda, sin esperar la respuesta de Rito; mientras Rito piensa, la web muestra "escribiendo…" con lo que está haciendo y el texto de su respuesta a medida que se escribe.

## App Android (APK)

`movil/` empaqueta la misma web con Capacitor, pero muestra solo a Rito para el capataz: el chat para marcar avances (fotos, videos, PDF, planillas y notas de voz) y sus tareas del día. La app y la web cargan solo dos capataces, uno por escenario: Ana Muñoz (Demo 1: falta avance físico) y Pedro Soto (Demo 2: faltan documentos). Elegir el capataz cambia el escenario en el teléfono y en la web; arriba se ve el escenario y si la app está sincronizada con la web. Esa misma vista se ve en la web con `?capataz` (por ejemplo https://syntaxis-lab.vercel.app/?capataz). El workflow **APK Android** de GitHub Actions la compila; en develop y main la publica en el release `apk`, así que se baja directo desde el teléfono en `https://github.com/hack-cchc-2026/syntaxis-lab/releases/download/apk/rito.apk`. La app pide Claude a https://syntaxis-lab.vercel.app; para otra URL, define la variable del repositorio `RITO_API_URL` (Settings → Secrets and variables → Actions → Variables) o pásala al lanzar el workflow a mano. En el teléfono, permite instalar apps de origen desconocido para abrir el APK. La versión se ve arriba a la derecha del chat, por ejemplo `v1.2.0 (42)`: el primer número sale de `frontend/package.json` (súbelo con cada entrega) y el de paréntesis es la compilación del workflow; el release `apk` muestra la misma versión en su título. Hay una sola APK y una sola web: cada entrega se mezcla en develop, que publica la web en Vercel y la APK con la misma versión.

Para compilarla en local (Node 24, JDK 21 y Android SDK): `cd frontend && npm ci && npm run build`, luego `cd ../movil && npm ci && npm run android && cd android && ./gradlew assembleDebug`.

## Pruebas

- `cd frontend && npm test`: recorre el flujo del capataz en modo simulado y falla si a su chat llega un monto, el EDP o la palabra cobro (RF-ROL-07, RF-MOV-11).
- `cd backend && pip install -r requirements-dev.txt && pytest`: la API key nunca vuelve al navegador y el servidor no entrega archivos fuera de la app.
- `npm ci && npm test` en la raíz: las funciones de Vercel contra una API de Anthropic simulada (streaming, reintento sin fallback, CORS y que la clave nunca vuelve).
- La CI (`.github/workflows/ci.yml`) corre las tres, revisa que `design/build/theme.css` esté al día, compila la web y construye la imagen Docker.

## Estructura

- `frontend/src/standalone/api.js`: lógica de la demo (agentes, prompts, motor AWP, curva S, EDP) que corre en el navegador.
- `frontend/src/App.jsx`, `styles.css`, `lib.js` (PDF con jsPDF, streaming), `edpZip.js` (carpeta del EDP en .zip con documentos sintéticos), `Md.jsx`: interfaz React.
- `design/tokens.json` → `design/build/theme.css` (con `node scripts/tokens.mjs`) y `frontend/src/index.css`: tokens de diseño y Tailwind.
- `design/avatar/`: fuentes del avatar Rito (poses en alta resolución e ícono Android).
- `docs/`: PRD, SRS y decisiones de arquitectura (`docs/adr/`). `openspec/`: changes de la metodología SDD.
- `backend/app/main.py`: `/api/llm` (puente de streaming a Claude, SSE) y `/api/settings` (modelo, esfuerzo, API key solo en memoria).
- `backend/app/llm.py`: cliente de Claude (modelo y esfuerzo configurables, pensamiento adaptativo, fallback del servidor ante rechazos).
- `backend/app/data.py`, `engine.py`, `agents.py`: versión Python original del motor y los agentes (de referencia; `seed.json` se genera desde `data.py`).
- `samples/`: fotos sintéticas de prueba.
- `api/` y `vercel.json`: funciones de Vercel (puente a Claude) para la versión publicada. `frontend/public/manifest.webmanifest` y `sw.js`: web instalable.
- `movil/`: app Android con Capacitor (el proyecto `android/` se genera, no se versiona).

Estado en memoria del navegador: recargar la página vuelve al inicio. Para producción: Postgres, bot real de Telegram/WhatsApp y almacenamiento de fotos. El sistema anterior con Supabase, login y app Expo quedó en la rama `archivo/sistema-supabase` (ver `docs/adr/0004-demo-rito-local.md`).

## Versión web sin instalar nada

`npm run build -- --mode standalone` (en `frontend/`) genera `dist-standalone/index.html`, un solo archivo donde la lógica del backend corre en el navegador (`src/standalone/api.js`, con los datos de `seed.json`). Si cambias `backend/app/data.py`, regenera `seed.json`.
