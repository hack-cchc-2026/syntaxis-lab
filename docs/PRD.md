# PRD: EDP 0 HH

Documento de requisitos de producto. Versión 0.1, 19 de diciembre de 2026. Equipo Syntaxis Lab, Hack CChC 2026.

> **Estado (19 dic 2026):** la demo implementa un subconjunto de este documento sobre Rito local, sin base de datos ni login. Ver [ADR 0004](adr/0004-demo-rito-local.md).

> Todos los datos de ejemplo de este repositorio son sintéticos (obra ficticia "Planta Concentradora Sur"). Nunca se versionan nombres, códigos, montos ni documentos reales de clientes o mandantes.

## 1. Visión

**Confeccionar un estado de pago (EDP) cuesta 0 horas hombre; las personas solo revisan.**

Un agente de IA recibe la evidencia que manda cada responsable de cuadrilla desde una app Android (fotos, audios y texto), la contrasta con el programa y la base de medición y pago (BMP) del contrato, actualiza el avance físico y arma el EDP del período. Oficina técnica revisa solo lo que el agente no pudo resolver, y el mandante aprueba, observa o rechaza partida por partida en el mismo sistema.

## 2. Problema

Cifras del "Estudio de la industria de la construcción en Chile" preparado para el hackathon (fuentes citadas en ese estudio):

- El plazo promedio de pago en Chile es de 44 días, 14 sobre el máximo legal de 30. La construcción concentra el 20% del monto moroso del país siendo el 9% de las empresas.
- Los contratos pierden en promedio 8,6% de su valor por mala gestión a lo largo de su ciclo de vida (WCC y Deloitte Legal).
- La productividad en edificación es de 0,24 m² por persona-día en Chile contra 0,37 m² en referentes OCDE, y faltan unos 188 mil trabajadores.
- 9 de cada 10 profesionales usan IA, pero 9 de cada 10 empresas no la tienen en procesos relevantes.

En obra, el EDP se arma a mano a fin de mes: oficina técnica persigue planillas, fotos y protocolos por WhatsApp y correo, digita cantidades y concilia con el mandante. Cada día de atraso en el EDP es un día más de financiamiento de la obra con capital propio o factoring. Pendiente: el equipo debe validar con una cifra propia cuántos días toma hoy armar un EDP.

## 3. Usuarios y roles

| Rol | Quién es | Qué necesita |
|---|---|---|
| Capataz o responsable de cuadrilla | En terreno, turno día o noche, con guantes y poca señal | Reportar en segundos con una foto o un audio; saber qué hacer hoy; que el agente le proponga alternativas si no puede avanzar. No ve el estado de pago ni montos: solo controla e informa avances |
| Oficina técnica (OT) | Arma y defiende el EDP | Revisar solo las excepciones, con la evidencia a la vista; mantener la BMP y los datos del contrato |
| Planificación | Dueño del programa | Gantt editable con predecesoras, responsables y filtros; importar y exportar Primavera P6 (.xer) |
| Gerencia de proyecto | Decide | Ver avance, plata en riesgo y atraso en pesos; preguntarle a la obra en lenguaje natural |
| Mandante o ITO (externo) | Aprueba el EDP | Ver cada partida con su respaldo; aprobar, observar o rechazar |
| Administrador | TI o jefe de proyecto | Usuarios, roles, permisos y datos maestros |

## 4. Objetivos y métricas de éxito

| Objetivo | Métrica | Meta de la demo |
|---|---|---|
| EDP sin digitación | HH de confección del EDP | 0 HH; solo revisión |
| Revisión enfocada | Partidas que requieren revisión humana | 20% o menos de las partidas del período |
| Reporte de terreno simple | Tiempo de un reporte desde la app | Menos de 30 segundos (foto + frase) |
| Trazabilidad | Partidas del EDP con evidencia enlazada | 100% |
| Cobro más rápido | Días desde el corte hasta el envío al mandante | Mismo día del corte |

## 5. Alcance

Prioridad MoSCoW. Lo marcado **Debe** es lo mínimo para la demo del domingo 20 de diciembre.

### 5.1 Plataforma y acceso
- **Debe**: inicio de sesión con Google y con correo y clave. Sin doble factor en esta etapa.
- **Debe**: roles, permisos y perfiles por proyecto (una persona puede tener roles distintos en proyectos distintos).
- **Debe**: navegación y pantallas según el rol.
- **Podría**: recuperación de clave por correo, invitación de usuarios por enlace.

### 5.2 Mantenedores de datos mínimos
- **Debe**: empresas (constructora y mandante), proyectos, contratos (precio unitario o suma alzada, retención, anticipo, reajuste en UF), itemizado de partidas, cuadrillas y turnos, personas.
- **Debe**: mantenedor de BMP por partida: unidad, criterio de medición, sub-etapas con % físico y % de pago, evidencia y documentos exigidos (por ejemplo protocolo de torque).
- **Debería**: estructura AWP (CWA, CWP, IWP), catálogo de causas de no avance, calendario de días no laborables.
- **Podría**: importar itemizado y BMP desde Excel.

### 5.3 Programa y Carta Gantt
- **Debe**: Gantt editable: crear, mover y redimensionar tareas; predecesoras (fin a comienzo, comienzo a comienzo, fin a fin, comienzo a fin, con desfase); responsable, cuadrilla, fechas y % de avance.
- **Debe**: filtros por área, cuadrilla, responsable, estado y ruta crítica; escala día, semana y mes.
- **Debería**: aviso del impacto de un cambio en sucesoras e hitos antes de guardar; importar y exportar .xer de P6 (ya existe en el prototipo).
- **Podría**: pedir cambios al programa en lenguaje natural ("mueve el grating al lunes y avísale a Pedro").

### 5.4 App Android del capataz ("amigo de obra")
El asistente de la app se llama **Rito**: un maestro de obra con casco amarillo, bigote y chaleco reflectante naranjo (`design/avatar/`, con cinco poses para cada estado de la conversación y el ícono de la app). Rito habla primero, tutea, usa frases cortas y nunca menciona montos.

- **Debe**: ingreso con Google o correo; tareas del turno; reportar avance con foto, audio o texto; respuesta del agente con lo que registró (tarea, cantidad, avance físico).
- **Debe**: el capataz no ve el estado de pago, montos ni precios en ninguna pantalla ni respuesta del agente.
- **Debe**: "no pude avanzar": registrar la causa y recibir de inmediato tareas alternativas listas para hacer.
- **Debería**: aviso proactivo de clima y de documentos pendientes; entrega de turno automática; funcionamiento sin señal con envío diferido.
- **Podría**: notificaciones push, lentes Meta como canal de captura (visión).

### 5.5 Agente y estado de pago
- **Debe**: el agente interpreta la evidencia y propone el avance por IWP y sub-etapa; **el código calcula los montos** (precio por cantidad según la BMP), nunca el modelo.
- **Debe**: bandeja de revisión de OT con evidencia, nivel de confianza del agente y acciones validar, validar parcial, pedir respaldo y observar.
- **Debe**: EDP con retención, amortización de anticipo y reajuste; PDF con anexo fotográfico; envío al mandante.
- **Debe**: portal del mandante: aprobar, observar con comentario, pedir respaldo o rechazar por partida.
- **Debería**: memoria de rechazos del mandante para anticipar observaciones en el siguiente EDP.
- **Podría**: war room con KPI (SPI, CPI, PPC) y chat gerencial (existen en el prototipo).

### 5.6 Fuera de alcance en esta etapa
Doble factor, WhatsApp en producción, app iOS, facturación electrónica con el SII, firma electrónica avanzada, multiempresa con facturación del servicio.

## 6. Diseño de experiencia

El lienzo de diseño tuvo seis direcciones visuales y el equipo eligió la **A. Plano técnico** (19-12-2026), con Tailwind y tokens editables para cambiar colores, tipografía y tamaños sin tocar componentes. Detalle en `docs/adr/0002-direccion-a-tailwind.md`; cada pantalla pasa por el agente revisor de UI/UX (`.claude/agents/revisor-ui-ux.md`). Principios comunes:

- El agente habla primero: propone, no espera que le pregunten.
- Se muestra lo que está haciendo el agente mientras trabaja (streaming de pasos).
- Cada monto se puede rastrear hasta su evidencia y su regla de la BMP.
- En la app móvil: objetivos táctiles de 48 px o más, alto contraste para uso al sol y con guantes, pocas pantallas.

## 7. Supuestos y dependencias

- Stack: Claude (Opus por defecto) para el agente, backend Python (FastAPI), web React con Tailwind, app Android con Expo (React Native) y NativeWind, Postgres. Detalle en `docs/SRS.md`; la elección de React frente a Angular está en `docs/adr/0001-react-y-expo.md`.
- Las cuentas de Google y la API key de Anthropic las administra el equipo fuera del repositorio.
- Demo con datos 100% sintéticos.

## 8. Riesgos

| Riesgo | Mitigación |
|---|---|
| No alcanza el tiempo para todo el alcance | Prioridad MoSCoW; la demo usa solo lo marcado Debe; tres frentes en paralelo |
| La IA lee mal una foto | Nivel de confianza visible; bajo el umbral va a revisión humana; nunca calcula montos |
| Sin señal en terreno | Cola local en la app y envío diferido |
| Datos reales filtrados en el repo público | Regla del repositorio: solo datos sintéticos; revisión en cada PR |

## 9. Hitos

| Cuándo | Qué |
|---|---|
| Sábado 19, mañana | Elegir diseño; PRD, SRS, changes de OpenSpec e issues |
| Sábado 19, tarde | Base del proyecto, acceso, mantenedores, Gantt y app en paralelo |
| Sábado 19, control de avance | Flujo de punta a punta con datos sintéticos |
| Domingo 20, mañana | Pulido, ensayo del pitch y entrega antes de las 14:00 |
