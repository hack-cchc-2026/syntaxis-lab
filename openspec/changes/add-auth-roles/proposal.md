# Proposal

## Why

El sistema necesita saber quién es cada persona y qué puede hacer en cada proyecto antes de construir cualquier otro módulo: el capataz solo reporta lo suyo, oficina técnica revisa, el mandante solo ve sus contratos. Hoy el prototipo no tiene usuarios ni permisos. Además, este change deja la base del monorepo sobre la que trabajan los otros cinco.

## What Changes

- Base del proyecto: monorepo `backend/` (FastAPI), `web/` (React + Vite + Tailwind), `mobile/` (Expo + NativeWind), `shared/` (tipos, cliente de la API, roles y permisos), `supabase/` (migraciones y semillas sintéticas), CI con lint y pruebas.
- Inicio de sesión con Google y con correo y clave, sin doble factor, en web y app.
- Solo entran personas registradas o invitadas; una cuenta desconocida no accede.
- Roles, permisos por módulo y acción, y perfiles (rol en un proyecto).
- Pantalla de administración de usuarios, roles y permisos.
- Endpoint `GET /me` con perfiles y permisos efectivos.
- Auditoría de cambios en permisos.

## Capabilities

### New Capabilities
- `auth`: identificación de personas con Google o correo y clave, sesiones y cierre de sesión.
- `access-control`: roles, permisos por módulo y acción, perfiles por proyecto y su aplicación en API e interfaz.

### Modified Capabilities

## Impact

- Nuevo: `backend/app/auth`, `backend/app/permisos`, migraciones de `persona`, `rol`, `permiso`, `perfil`, `auditoria`.
- Nuevo: pantallas de ingreso (web y app) y de administración de usuarios y roles.
- Dependencias: Supabase (Auth, Postgres), `supabase-js`, `python-jose` o `pyjwt` para validar JWT.
- Todos los demás changes dependen de `GET /me` y del middleware de permisos.
