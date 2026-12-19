# Spec Delta

## Purpose

Darle al capataz o responsable de cuadrilla una app Android que actúe como su amigo de obra: le dice qué hacer, recibe su evidencia y le responde con lo que registró y lo que falta para cerrar cada tarea, sin mostrarle montos ni el estado de pago.

## ADDED Requirements

### Requirement: Ingreso en la app
The app SHALL let registered people sign in with Google or with email and password, without a second factor, and SHALL keep the session until they sign out.

#### Scenario: Volver a abrir la app
- **WHEN** un capataz que ya entró abre la app al día siguiente
- **THEN** llega directo a la pantalla Hoy sin volver a ingresar

### Requirement: Tareas del turno
The app SHALL show the tasks of the person's crew for the current shift with progress, status and what is missing to close each task.

#### Scenario: Tarea con documento pendiente
- **WHEN** una tarea del turno está al 85% y su BMP exige un protocolo que no se ha registrado
- **THEN** la tarjeta muestra el avance y el texto "Falta protocolo de torque para cerrar la tarea", sin montos

### Requirement: Reporte con foto, audio o texto
The app SHALL let the person report progress with a photo from camera or gallery, a voice note or text, in a conversation with the agent, and SHALL show the agent's steps while it works.

#### Scenario: Foto y frase
- **WHEN** el capataz envía una foto con el texto "listos los arriostramientos del eje C"
- **THEN** ve en segundos los pasos del agente y luego la respuesta con tarea, cantidad y avance físico registrados, sin ningún monto

#### Scenario: Audio
- **WHEN** el capataz graba un audio de 20 segundos describiendo el avance
- **THEN** el agente lo transcribe, muestra lo que entendió y responde igual que con texto

### Requirement: No pude avanzar
The app SHALL let the person report that the crew could not progress; the agent MUST record the cause and SHALL immediately propose 2 to 3 alternative tasks ready for the shift.

#### Scenario: Lluvia
- **WHEN** el capataz escribe "no pudimos seguir, está lloviendo fuerte"
- **THEN** la causa queda registrada como clima, el agente propone tareas que se pueden hacer bajo techo y avisa a oficina técnica si el capataz elige una

### Requirement: Avisos proactivos
The app SHALL show agent-initiated messages about weather, pending documents and rescheduled tasks.

#### Scenario: Pronóstico de lluvia
- **WHEN** el pronóstico indica lluvia desde las 15:00 y hay izajes programados en la tarde
- **THEN** al iniciar el turno el agente propone adelantar los izajes

### Requirement: Sin señal
The app SHALL queue reports when there is no connection and send them when it returns, without duplicates.

#### Scenario: Reporte sin señal
- **WHEN** el capataz envía una foto sin señal
- **THEN** el mensaje queda marcado "Pendiente de envío" y se envía solo al volver la señal, una sola vez

### Requirement: Sin información de pago para el capataz
The app MUST NOT show payment statement data, amounts, prices or money figures of any kind to a person with the capataz role; it SHALL speak only of tasks, quantities, physical progress and pending evidence.

#### Scenario: Respuesta del agente al capataz
- **WHEN** el agente responde a un reporte que hace avanzar una partida pagable
- **THEN** la respuesta menciona la tarea, la cantidad y el avance físico, y no incluye montos, precios ni el estado de pago

#### Scenario: Pregunta por plata
- **WHEN** un capataz pregunta "¿cuánto vamos a cobrar este mes?"
- **THEN** el agente responde que esa información la maneja oficina técnica y ofrece mostrar el avance de su cuadrilla

### Requirement: Usabilidad en terreno
The app MUST use touch targets of at least 48 dp and text contrast of at least 4.5:1.

#### Scenario: Revisión de accesibilidad
- **WHEN** se revisa cada pantalla con el escáner de accesibilidad de Android
- **THEN** no hay objetivos táctiles menores a 48 dp ni textos bajo 4.5:1

### Requirement: Rito, el asistente del capataz
The app SHALL present the agent as "Rito", showing Rito's avatar in the header and next to each agent message, and Rito's messages SHALL use short sentences in informal Chilean Spanish (tuteo) without amounts.

#### Scenario: Bienvenida del turno
- **WHEN** el capataz abre la app al inicio del turno día
- **THEN** ve a Rito saludándolo por su nombre con las tareas del turno y lo que falta para cerrarlas, sin cifras en pesos

### Requirement: Uso en terreno
The app SHALL use a base text size of at least 16 px, never show text under 14 px, and make every touch target at least 48 dp, including each item of the bottom navigation bar.

#### Scenario: Con guantes
- **WHEN** el capataz toca el ícono de cámara en la barra inferior con guantes
- **THEN** el área táctil de 48 dp o más abre la cámara al primer intento
