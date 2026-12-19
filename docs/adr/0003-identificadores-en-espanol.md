# ADR 0003: Identificadores del código en español del dominio

- **Estado:** aceptada
- **Fecha:** 19-12-2026
- **Relacionadas:** CLAUDE.md y AGENTS.md (reglas), PR de datos maestros

## Contexto

Las reglas del repositorio pedían identificadores en inglés y textos en español. El código ya mezclado (acceso, permisos, mantenedores, BMP, semilla) usa identificadores en español, y la revisión automática del PR de datos maestros lo marcó. Renombrar todo costaba una a dos horas del único día de desarrollo del hackathon.

## Decisión

Los identificadores del código van en **español del dominio**: `partida`, `cuadrilla`, `avance_propuesto`, `armar_edp`, `bmp_vigente`. Sin tildes ni ñ en los identificadores (`anio`, `revision`). Las palabras técnicas que no tienen traducción habitual quedan como en las bibliotecas (`router`, `client`, `hook`, `props`, `id`). Textos de la app y documentación siguen en español de Chile.

## Consecuencias

- El código habla el mismo idioma que el negocio y que los mantenedores: una persona de oficina técnica reconoce `pct_pago_sin_documento` o `cuadrilla_turno` sin traducir.
- No hay renombre masivo ni mezcla de dos idiomas en el dominio.
- Quien venga de otro equipo tendrá que leer español; las APIs públicas (rutas y campos JSON) ya estaban en español por la misma razón.
