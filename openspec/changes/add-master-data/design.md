# Design

## Context

Depende de `add-auth-roles` (permisos del módulo Mantenedores y BMP). El prototipo trae una BMP estándar ficticia y un contrato ficticio que sirven de semilla.

## Goals / Non-Goals

**Goals:**
- CRUD consistente para todos los mantenedores con un patrón único de pantalla (tabla + panel lateral).
- Validaciones que protejan el cálculo del EDP (suma de % de pago = 100%).

**Non-Goals:**
- Importación masiva desde Excel (queda como mejora; el formato real de los clientes es confidencial y no se versiona).

## Decisions

1. **Un patrón genérico de mantenedor en la web** (lista con búsqueda y filtros, formulario lateral, confirmación al eliminar) configurado por entidad. Alternativa: pantallas a mano por entidad; más lento y menos consistente.
2. **BMP versionada**: cada edición crea una nueva versión con `vigente_desde`; los EDP guardan la versión usada. Así un cambio no altera EDP enviados.
3. **Sub-etapas con % físico y % de pago separados**, porque el avance físico y lo que se paga no coinciden (por ejemplo, montaje 100% físico pero 70% pagable sin protocolo).
4. **Eliminación lógica** (campo `activo`) para entidades referenciadas por reportes o EDP.
5. **RUT chileno validado** con dígito verificador en backend y web.

## Risks / Trade-offs

- [Datos reales en la semilla] → La semilla solo usa la obra ficticia; revisión en PR.
- [Mucho mantenedor para un día] → Prioridad: contrato, partidas, BMP, cuadrillas, personas. AWP y catálogos pueden quedar con semilla y solo lectura.
