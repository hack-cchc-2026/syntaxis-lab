# Syntaxis Lab

Repositorio del equipo **Syntaxis Lab** en el Hack 2026 CChC (18 al 20 de diciembre de 2026).

**Track:** Agentes para la obra

## EDP 0 HH

Agente que arma el estado de pago (EDP) de una obra de montaje industrial a partir de los avances que informan los capataces desde terreno. Confeccionar el EDP cuesta 0 HH: las personas solo revisan y aprueban.

- **Producto:** [docs/PRD.md](docs/PRD.md)
- **Requisitos de software:** [docs/SRS.md](docs/SRS.md)
- **Trabajo por persona e issues:** [docs/issues.md](docs/issues.md)
- **Cambios en curso (OpenSpec):** [openspec/changes](openspec/changes)
- **Decisiones de arquitectura:** [docs/adr](docs/adr) (React y Expo frente a Angular; dirección A con Tailwind)
- **Diseño:** tokens en [design/tokens.json](design/tokens.json); el asistente de la app se llama Rito ([design/avatar](design/avatar))

## Cómo trabajamos

Usamos [OpenSpec](https://github.com/Fission-AI/OpenSpec) con *changes*: cada funcionalidad tiene su propuesta, specs, diseño y tareas en `openspec/changes/<change>/`. Cada issue de GitHub apunta a un change y a los requisitos (RF) del SRS.

```bash
npm install -g @fission-ai/openspec   # una vez
openspec list                         # changes activos
openspec show add-auth-roles          # ver un change
openspec validate --all               # validar specs
openspec archive add-auth-roles       # al terminar un change
```

Para cambiar colores, tipografía o tamaños: edita `design/tokens.json` y corre `node scripts/tokens.mjs`.

### Ramas (gitflow)

- `main`: lo que se presenta. Solo recibe merges desde `release/*` o `hotfix/*`.
- `develop`: integración. Todo entra por PR con CI en verde.
- `feature/<tema>`: una rama por tarea o grupo de tareas de un change, creada desde `develop` (por ejemplo `feature/base-monorepo`, `feature/edp-motor`).
- `release/<versión>` antes de la demo y `hotfix/<tema>` para arreglos urgentes sobre `main`.
- Los PR se integran con merge commit (sin squash) para poder revertir un PR completo con `git revert -m 1 <merge>`.

## Desarrollo local

Requisitos: Node 22 con pnpm 10, Python 3.12 con [uv](https://docs.astral.sh/uv/), Docker (para Supabase local).

```bash
pnpm install                        # web, app y shared
npx supabase start                  # Postgres, Auth y Storage locales (Docker)
cp backend/.env.example backend/.env
cd backend && uv sync && uv run alembic upgrade head
uv run uvicorn app.main:app --reload    # API en http://127.0.0.1:8000/docs
pnpm dev:web                        # web en http://localhost:5173
pnpm dev:mobile                     # app con Expo Go (ver mobile/.env.example)
```

O el backend en Docker, con Supabase ya levantado: `docker compose up --build`.

El PDF del EDP usa WeasyPrint, que necesita Pango. En Linux: `apt install libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0`. En Windows, instala GTK con MSYS2 (`pacman -S mingw-w64-x86_64-pango`) y define `WEASYPRINT_DLL_DIRECTORIES=C:\msys64\mingw64\bin`, o usa el backend en Docker. Sin Pango la API funciona igual y solo la descarga del PDF responde 503.

| Estructura | Contenido |
|---|---|
| `backend/` | FastAPI, SQLAlchemy y Alembic (`alembic/versions`) |
| `web/` | React + Vite + TypeScript + Tailwind v4 |
| `mobile/` | Expo SDK 58 (Android) + NativeWind |
| `shared/` | Roles, módulos, acciones y formatos chilenos compartidos |
| `design/` | Tokens de diseño y temas generados (`design/build/`) |
| `supabase/` | Configuración de Supabase local |

Chequeos (los mismos del CI): `pnpm lint`, `pnpm typecheck`, `pnpm test`, `pnpm build:web` y, en `backend/`, `uv run ruff check .` y `uv run pytest`. Las pruebas de migraciones usan una base aparte en `TEST_DATABASE_URL`.

Cada pantalla pasa por el subagente `revisor-ui-ux` (`.claude/agents/revisor-ui-ux.md`) antes de cerrarse.

Para crear los issues en GitHub (todavía no; cuando el equipo lo decida, requiere `gh auth login`):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\crear-issues.ps1
```

## Reglas del repo

- El repositorio es público: **solo datos sintéticos**. Nunca nombres, códigos ni montos reales de mandantes, contratos o personas.
- Nada de secretos en git: las claves van en `.env` (ignorado).
- El LLM interpreta y el código calcula: ningún monto sale del modelo.
- El capataz no ve el estado de pago ni montos; solo informa y controla avances.
