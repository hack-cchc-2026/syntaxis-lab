# Design

## Context

Repositorio vacío salvo el README. El prototipo (lógica en el navegador) se porta al backend. Hay un día de desarrollo y tres personas, así que la autenticación no debe construirse desde cero.

## Goals / Non-Goals

**Goals:**
- Login con Google y correo/clave funcionando en web y Android el mismo día.
- Un único punto de verdad de permisos en el backend.

**Non-Goals:**
- Doble factor, SSO corporativo (SAML), multiempresa con facturación.

## Decisions

1. **Supabase Auth** para Google y correo/clave. Alternativas: Authlib + JWT propio (más trabajo, más riesgo en un día), Firebase Auth (no trae Postgres). Supabase entrega Auth, Postgres y Storage con un solo proveedor y `supabase start` local.
2. **El backend valida el JWT de Supabase** (JWKS) en cada request y resuelve la persona por `auth_uid`. Los permisos se evalúan en FastAPI, no con RLS, para mantener la lógica en un solo lugar y testeable. RLS queda como defensa adicional en Storage.
3. **Registro cerrado**: el primer ingreso con Google se acepta solo si el correo existe en `persona` o tiene una invitación vigente. Así no entra cualquiera con cuenta de Google.
4. **Modelo de permisos**: `permiso(rol, modulo, accion)` con acciones `ver|crear|editar|aprobar|eliminar`; `perfil(persona, proyecto, rol)`. Dependencia de FastAPI `requiere(modulo, accion)` que toma el proyecto de la ruta. Matriz inicial en `docs/SRS.md` sección 7, cargada por semilla.
5. **Monorepo** con carpetas `backend/`, `web/`, `mobile/`, `shared/`, `design/` y `supabase/`; pnpm workspaces para `web`, `mobile` y `shared` (ver `docs/adr/0001-react-y-expo.md`). Un solo `docker-compose` para backend y Supabase local.

## Risks / Trade-offs

- [Dependencia de un proveedor externo] → Se aísla en un módulo `auth`; cambiar a JWT propio solo toca ese módulo.
- [Configurar el cliente OAuth de Google para Android toma tiempo (SHA-1 del keystore)] → Persona 3 lo hace temprano; mientras, la app entra con correo y clave.
- [Permisos solo en la interfaz] → Prohibido: cada endpoint declara su permiso y hay pruebas que verifican 403.

## Migration Plan

Proyecto nuevo, sin migración. Semilla con usuarios sintéticos por rol para la demo.
