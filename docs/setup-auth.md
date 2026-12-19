# Configurar el ingreso (Supabase Auth)

Cómo quedan el ingreso con Google y con correo y clave (change `add-auth-roles`, RF-AUT-01 a RF-AUT-04), en local y en el proyecto de Supabase de la demo. Ninguna credencial va en el repositorio.

## Cómo funciona

1. La web y la app ingresan con Supabase Auth (Google o correo y clave, sin segundo factor).
2. Cada request a la API lleva el token de Supabase. La API lo valida con las claves públicas de `{SUPABASE_URL}/auth/v1/.well-known/jwks.json` (firma ES256); un token ausente, vencido o alterado recibe 401.
3. **Registro cerrado:** en el primer ingreso la API busca a la persona por el correo del token. Entra si existe en `persona` (registrada por un administrador) o si tiene una invitación vigente en `invitacion`, que crea la persona y su perfil. Cualquier otra cuenta recibe 403 con "Tu cuenta no tiene acceso. Pide una invitación al administrador del proyecto." y la web cierra la sesión.
4. Los correos se confirman antes de ingresar (`enable_confirmations`), para que nadie tome una invitación ajena registrándose con ese correo. Los usuarios de la semilla se crean ya confirmados; en local los correos llegan a Mailpit (http://127.0.0.1:54324).
5. **Sin API de datos de Supabase:** la web y la app usan Supabase solo para ingresar; los datos pasan siempre por la API, que conecta como dueña de las tablas y aplica los permisos por rol. La migración `0003` deja cada tabla con RLS activo, sin políticas y sin privilegios para los roles `anon` y `authenticated`, así que la URL `/rest/v1` y GraphQL de Supabase no leen ni escriben nada con la clave anónima ni con el token de un usuario. Toda tabla nueva debe activar RLS en su migración; la prueba `test_rls_activo_en_todas_las_tablas` falla si alguna queda sin él.

## Local

```bash
npx supabase start                         # muestra la URL, la publishable key y la secret key
cp backend/.env.example backend/.env       # pega la secret key en SUPABASE_SECRET_KEY
cp web/.env.example web/.env.local         # pega la publishable key en VITE_SUPABASE_PUBLISHABLE_KEY
cd backend
uv run alembic upgrade head
uv run python -m app.seed --auth           # roles, permisos, proyectos y personas sintéticas
```

Usuarios sintéticos (clave `edp0hh-local` en Supabase local, o la de `SEED_PASSWORD`):

| Correo | Rol |
|---|---|
| `admin@pcs.example` | admin en PCS y ACN |
| `gerencia@pcs.example` | gerencia en PCS |
| `ot@pcs.example` | oficina técnica en PCS y lectura en ACN |
| `planificacion@pcs.example` | planificación en PCS |
| `capataz.dia@pcs.example`, `capataz.noche@pcs.example` | capataz en PCS |
| `mandante@pcs.example` | mandante en PCS |
| `lectura@pcs.example` | lectura en PCS |

El correo y la clave funcionan sin más configuración. Google necesita el cliente OAuth de la sección siguiente: guarda sus datos en `supabase/.env` (ignorado por git) y reinicia Supabase.

```bash
# supabase/.env
SUPABASE_AUTH_EXTERNAL_GOOGLE_CLIENT_ID=<id>.apps.googleusercontent.com
SUPABASE_AUTH_EXTERNAL_GOOGLE_SECRET=<secreto>
```

```bash
npx supabase stop && npx supabase start
curl -s http://127.0.0.1:54321/auth/v1/settings   # "external": {"google": true, "email": true, ...}
```

## Cliente OAuth de Google

En [Google Cloud Console](https://console.cloud.google.com/), con el proyecto del equipo:

1. **APIs y servicios > Pantalla de consentimiento de OAuth:** tipo externo, nombre "EDP 0 HH", alcances `openid`, `email` y `profile`. Mientras esté en modo de prueba, agrega como usuarios de prueba las cuentas del equipo.
2. **Credenciales > Crear credenciales > ID de cliente de OAuth > Aplicación web:**
   - Orígenes de JavaScript autorizados: `http://localhost:5173`, `http://127.0.0.1:5173` y la URL pública de la web de la demo.
   - URI de redireccionamiento autorizados: `http://127.0.0.1:54321/auth/v1/callback` (local) y `https://<ref>.supabase.co/auth/v1/callback` (proyecto de Supabase).
   - Copia el ID de cliente y el secreto a `supabase/.env` (local) y al panel de Supabase (demo).
3. **Android (app del capataz):** crea otro ID de cliente de tipo **Android** con el paquete `cl.syntaxislab.edp0hh` y la huella SHA-1 del certificado con que se firma el APK:
   - APK de EAS: `npx eas-cli@latest credentials` muestra la SHA-1 del keystore.
   - Build local de depuración: `keytool -list -v -keystore ~/.android/debug.keystore -alias androiddebugkey -storepass android -keypass android`.
   - En el panel de Supabase, en el proveedor Google, agrega el ID del cliente Android en "Client IDs" junto al de la web (separados por coma) para aceptar los tokens que entrega Google en el teléfono.
   - Mientras la SHA-1 no esté lista, la app entra con correo y clave (riesgo anotado en el diseño del change).

## Proyecto de Supabase de la demo

En el panel de Supabase del proyecto:

- **Authentication > Sign In / Providers:** Email habilitado con "Confirm email"; Google habilitado con el ID de cliente web (y el de Android en "Client IDs") y su secreto.
- **Authentication > URL Configuration:** Site URL con la URL pública de la web; Redirect URLs con esa URL y `edp0hh://`.
- La API solo necesita `SUPABASE_URL` (valida con JWKS). Si el proyecto aún firma con HS256 heredado, define también `SUPABASE_JWT_SECRET`.
- Claves de API nuevas de Supabase: la **publishable key** (`sb_publishable_...`) va en la web y la app; la **secret key** (`sb_secret_...`) solo en `backend/.env` para correr la semilla, y nunca en la web ni en la app. La secret key no es un JWT: la semilla la manda solo en la cabecera `apikey`. Las claves heredadas (anon y service_role) siguen sirviendo mientras el proyecto las tenga activas.
- La API no usa ninguna de esas claves: valida el token de cada usuario con las claves públicas de firma (JWKS), así que no cambia al pasar a las claves nuevas ni al desactivar las heredadas.
