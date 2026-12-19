# Tasks

## 1. Base del proyecto

- [x] 1.1 Crear monorepo con pnpm workspaces: `backend/` (FastAPI, Python 3.12, uv o pip), `web/` (Vite + React + TS + Tailwind v4 con `design/build/theme.css`), `mobile/` (Expo SDK 58 + TS + NativeWind con `design/build/nativewind-theme.cjs`), `shared/` (TS), `supabase/`; verificar que `docker compose up` levanta backend y `supabase start` levanta Postgres y Auth locales
- [ ] 1.2 CI en GitHub Actions con ruff + pytest (backend) y eslint + tsc (web y mobile); verificar que el workflow pasa en un PR vacío
- [x] 1.3 `.env.example` por app y `.gitignore` que excluye `.env`; verificar con `git check-ignore`
- [x] 1.4 Migración inicial de `persona`, `rol`, `permiso`, `perfil`, `proyecto` y `auditoria` con Alembic; verificar `alembic upgrade head` en Supabase local

## 2. Autenticación

- [x] 2.1 Habilitar proveedores Google y correo/clave en Supabase; documentar en `docs/setup-auth.md` cómo crear el cliente OAuth (web y Android con SHA-1)
- [x] 2.2 Validación del JWT de Supabase (JWKS) como dependencia FastAPI; pruebas de token válido, vencido y alterado (401)
- [x] 2.3 Registro cerrado: rechazar cuentas sin persona ni invitación; prueba con cuenta desconocida
- [x] 2.4 Pantalla de ingreso web con Google y correo/clave según la dirección de diseño elegida; verificar ingreso de punta a punta en local (verificado con correo y clave en navegador; Google requiere el cliente OAuth de `docs/setup-auth.md`)
- [ ] 2.5 Pantalla de ingreso de la app Android (coordinar con `add-foreman-mobile-app`); verificar en emulador

## 3. Roles y permisos

- [x] 3.1 Semilla de roles y matriz de permisos de `docs/SRS.md` sección 7, y usuarios sintéticos por rol; verificar con `GET /me` de cada uno
- [x] 3.2 Dependencia `requiere(modulo, accion)` que resuelve el proyecto de la ruta; pruebas de 403 por rol para cada módulo
- [ ] 3.3 Filtro de mandante por contratos propios; prueba de 404 para contrato ajeno (necesita `contrato` y `empresa` de `add-master-data`)
- [x] 3.4 Endpoint `GET /me` y selector de proyecto en web; verificar cambio de rol al cambiar de proyecto
- [ ] 3.5 Pantalla de administración: personas, invitaciones, perfiles y matriz de permisos editable con auditoría; verificar que un cambio aplica en la request siguiente
