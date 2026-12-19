# Tasks

## 1. Modelo y API

- [x] 1.1 Migraciones de empresa, contrato, partida, cuadrilla, turno, cuadrilla_turno, cwa, cwp, iwp, causa_no_avance, calendario; verificar `alembic upgrade head` (migración `0004`, con RLS en cada tabla nueva)
- [x] 1.2 Endpoints CRUD con permisos del módulo Mantenedores y eliminación lógica; pruebas de 403, de código duplicado y de desactivación con referencias (patrón único en `app/maestros/crud.py`; errores 422 en español con el campo)
- [x] 1.3 Validador de RUT con pruebas de dígitos correctos e incorrectos (incluye K)
- [x] 1.4 Migraciones de bmp y sub_etapa con versión y vigencia; endpoint `GET/PUT /partidas/{id}/bmp`; prueba de suma de % de pago = 100 y de versión conservada por EDP enviado (cada guardado crea versión; `bmp_vigente(partida, fecha)` da la versión del corte; guardar el id en el EDP queda en `add-edp-review`)
- [x] 1.5 Plantillas de BMP estándar (estructura metálica, piping, eléctrico, equipos, obras civiles) en semilla; prueba de copia independiente

## 2. Semilla sintética

- [x] 2.1 Portar la obra ficticia del prototipo (contrato, 8 partidas con BMP, cuadrillas por turno, AWP) a la semilla `uv run python -m app.seed` (`app/seed_obra.py`; no `supabase/seed.sql`, porque el esquema lo crea Alembic después de `supabase db reset`); verificar que la web lista todo
  - Verificado en Chrome con ot@pcs.example: contrato CT-PCS-001, 8 partidas (total $3.595.600.000), BMP de E-01 con 6 sub-etapas, C1 con capataz de día y de noche, 18 IWP. RUT de empresas ficticios (77.777.777-7 y similares).

## 3. Pantallas web

- [ ] 3.1 Componente genérico de mantenedor (tabla con búsqueda, filtros, formulario lateral, confirmación) con la dirección de diseño elegida; verificar con personas y cuadrillas
  - Hecho el componente (web/src/maestros/Mantenedor.tsx) y verificado con cuadrillas y capataz por turno. Falta el mantenedor de personas (hoy solo existe GET /proyectos/{id}/personas).
- [ ] 3.2 Pantallas de empresas, proyectos, contratos, partidas, cuadrillas y turnos, personas; verificar CRUD de punta a punta con usuario oficina técnica
  - Hechas: empresas, contratos, partidas, turnos, cuadrillas, capataz por turno, CWA, CWP, IWP, causas de no avance y días no laborables (crear, editar, error junto al campo, código duplicado; eliminar lo hace admin). Faltan proyectos (hoy solo PATCH /proyectos/{id}) y personas.
- [x] 3.3 Editor de BMP: sub-etapas en filas editables, suma de % en vivo, evidencia y documentos exigidos, aplicar plantilla, historial de versiones; verificar que no guarda si no suma 100%
  - Verificado en Chrome: con 95 % el botón Guardar queda desactivado y dice cuánto falta; con 100 % guarda una versión nueva y aparece en el historial. Mandante y gerencia la leen como texto (solo lectura).
