# Issues para paralelizar el trabajo

Fuente: `scripts/issues.json`. **Todavía no se crean en GitHub** (decisión del equipo, 19-12-2026). Cuando se decida, créalos en GitHub con `scripts/crear-issues.ps1` (Windows) o `scripts/crear-issues.sh` (bash); ambos usan `gh`.

## Persona 1: backend y plataforma

| # | Issue | Change | Requisitos | Depende de |
|---|---|---|---|---|
| 1 | Base: monorepo, CI y Supabase local | `add-auth-roles` | — | — |
| 2 | Login con Google y con correo y clave (sin doble factor) | `add-auth-roles` | RF-AUT-01 a RF-AUT-04 | Base |
| 3 | Roles, permisos, perfiles y GET /me | `add-auth-roles` | RF-ROL-01 a RF-ROL-05, RF-ROL-07 | Login |
| 4 | Pantalla de administración de usuarios, roles y permisos | `add-auth-roles` | RF-ROL-02, RF-ROL-06 | Roles; Diseño: tokens de la dirección A |
| 5 | API de mantenedores: empresas, proyectos, contratos, partidas, cuadrillas, turnos y personas | `add-master-data` | RF-MAN-01 a RF-MAN-10 | Roles |
| 6 | BMP: API, versionado y plantillas estándar | `add-master-data` | RF-BMP-01 a RF-BMP-05 | API de mantenedores |
| 7 | Pantallas de mantenedores y editor de BMP | `add-master-data` | RF-MAN-*, RF-BMP-01 a RF-BMP-04 | API de mantenedores; BMP; Diseño: tokens de la dirección A |
| 8 | Semilla sintética de la obra de demo | `add-master-data` | RNF-04 | API de mantenedores |

## Persona 2: web

| # | Issue | Change | Requisitos | Depende de |
|---|---|---|---|---|
| 9 | Diseño: conectar tokens de la dirección A (Tailwind) y componentes base | `add-web-design-system` | RF-UI-01, RNF-06 | — |
| 10 | App shell web: navegación por rol, selector de proyecto y asistente global | `add-web-design-system` | RF-UI-02, RF-UI-03, RF-ROL-04 | Roles; Diseño: tokens de la dirección A |
| 11 | Programa: prueba de concepto de SVAR Gantt y backend (CRUD, CPM, ciclos, simulación) | `add-schedule-gantt` | RF-PRG-02, RF-PRG-04, RF-PRG-07, RF-PRG-08, RF-PRG-12 | API de mantenedores |
| 12 | Pantalla Programa: Gantt editable con filtros, ruta crítica y vista previa de impacto | `add-schedule-gantt` | RF-PRG-01 a RF-PRG-08 | Programa: backend; Diseño |
| 13 | Importar y exportar .xer de Primavera P6 | `add-schedule-gantt` | RF-PRG-09 | Programa: backend |
| 14 | Bandeja de revisión de OT, PDF del EDP y portal del mandante | `add-edp-review` | RF-EDP-02 a RF-EDP-08 | Motor de EDP; Diseño |

## Persona 3: móvil y agentes

| # | Issue | Change | Requisitos | Depende de |
|---|---|---|---|---|
| 15 | App Android: base Expo, ingreso y APK | `add-foreman-mobile-app` | RF-MOV-01, RF-AUT-01, RF-AUT-02 | Login |
| 16 | App Android: Hoy, conversación, cámara, audio y "no pude avanzar" | `add-foreman-mobile-app` | RF-MOV-02 a RF-MOV-06, RF-MOV-11 | App base; Agente de terreno |
| 17 | App Android: cola sin señal, avisos proactivos y accesibilidad | `add-foreman-mobile-app` | RF-MOV-07 a RF-MOV-09, RNF-05 | App: pantallas |
| 18 | Agente de terreno con Claude: contexto, avance con confianza, evidencia faltante y SSE | `add-edp-review` | RF-AGT-01 a RF-AGT-05 | Roles; BMP; Programa: backend |
| 19 | Motor de EDP: cálculo y armado al corte | `add-edp-review` | RF-EDP-01, RF-EDP-05, RF-EDP-07 | BMP |
| 20 | Demo: guion de 5 pasos ensayado de punta a punta | `add-edp-review` | PRD sección 4 | Todos los anteriores |

## Orden sugerido

1. Persona 1 parte con Base y Login (bloquean a todos). Persona 2 con Diseño (tokens ya listos en `design/`) y la prueba de concepto de la Gantt. Persona 3 con la app base y el motor de EDP, que no dependen de la API.
2. Al tener Roles y la API de mantenedores, se conectan Gantt, agente y bandeja.
3. Sábado en la tarde: flujo de punta a punta con la semilla. Domingo: pulido y ensayo de la demo.
