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
