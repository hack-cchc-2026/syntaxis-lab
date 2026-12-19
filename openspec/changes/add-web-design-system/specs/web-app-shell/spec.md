# Spec Delta

## Purpose

Dar a la web una estructura común: navegación según el rol, cambio de proyecto, asistente IA disponible en todas las pantallas y reglas de accesibilidad.

## ADDED Requirements

### Requirement: Navegación por rol
The web SHALL show only the modules the active role can see in the active project.

#### Scenario: Mandante
- **WHEN** un usuario mandante entra a la web
- **THEN** solo ve Estados de pago de sus contratos y su perfil

### Requirement: Selector de proyecto
The web SHALL let people with profiles in several projects switch project from the header, updating navigation and data without signing in again.

#### Scenario: Cambiar de proyecto
- **WHEN** una persona cambia del proyecto A al B
- **THEN** la pantalla actual recarga con los datos de B o, si su rol en B no tiene ese módulo, vuelve al inicio de B

### Requirement: Asistente global
The web SHALL offer the AI assistant from every screen, receiving the current screen's context.

#### Scenario: Preguntar desde la Gantt
- **WHEN** planificación abre el asistente en Programa y pregunta "¿qué tareas puedo adelantar si llueve?"
- **THEN** la respuesta usa las tareas del programa visible

### Requirement: Accesibilidad
The web MUST meet WCAG 2.2 AA for text contrast and visible keyboard focus, and every icon-only button MUST have an accessible name.

#### Scenario: Navegación con teclado
- **WHEN** una persona recorre la bandeja de revisión solo con Tab y Enter
- **THEN** alcanza y activa cada acción con el foco visible

### Requirement: Tokens de diseño editables
The web and the app SHALL take every color, font family, font size, line height, radius and spacing unit from `design/tokens.json` through the generated Tailwind themes, and components MUST NOT hardcode color values, font sizes or font families.

#### Scenario: Cambiar el color principal
- **WHEN** alguien cambia `color.primary` en `design/tokens.json` y corre `node scripts/tokens.mjs`
- **THEN** botones, enlaces y barras de avance de la web y de la app usan el nuevo color al recompilar, sin editar componentes

#### Scenario: Paleta cerrada
- **WHEN** un componente usa una clase de la paleta por defecto de Tailwind como `bg-blue-600`
- **THEN** la clase no genera estilos y el revisor de UI/UX la marca como hallazgo
