# Rito, el asistente de la app del capataz

Rito es un maestro de obra con casco amarillo, bigote y chaleco reflectante. Es una ilustración 3D original y sintética. Lámina completa: [`rito-kit.png`](rito-kit.png).

- `rito.png` y `rito-cara.png`: avatar por defecto (igual a la pose "saluda").
- `poses/`: cada pose en cuerpo completo (1024 px) y cara (512 px), con fondo transparente.
- `icono-android/`: ícono adaptativo de Android y versión para la tienda.

## Cuándo usar cada pose

| Pose | Archivos | En la app del capataz | En la web |
|---|---|---|---|
| Saluda | `rito-saluda*.png` | Inicio de turno y bienvenida. Pose por defecto | Asistente en reposo |
| Piensa | `rito-piensa*.png` | Mientras Rito procesa una foto, un audio o un texto (con el paso en curso: "Revisando la foto…") | Mientras el agente trabaja |
| Celebra | `rito-celebra*.png` | Tarea o IWP cerrado, o meta del turno cumplida | EDP aprobado por el mandante (solo roles que ven el EDP) |
| Lluvia | `rito-lluvia*.png` | Alerta de clima con tareas alternativas | Alerta de clima en el programa |
| Foto | `rito-foto*.png` | Falta evidencia o la foto salió borrosa | — |

**Regla del capataz (RF-ROL-07, RF-MOV-11):** en la app del capataz, Rito nunca celebra ni menciona el estado de pago ni montos. La lámina muestra "EDP aprobado" como ejemplo de la pose "celebra"; en la app esa pose se usa solo para avances (tarea cerrada, meta del turno).

En burbujas de chat usar la versión cara reducida a 128 px; la de cuerpo completo solo en pantallas grandes (bienvenida, estados vacíos).

## Ícono de la app (Expo)

```json
{
  "expo": {
    "icon": "../design/avatar/icono-android/ic_play_store_512.png",
    "android": {
      "adaptiveIcon": {
        "foregroundImage": "../design/avatar/icono-android/ic_launcher_foreground.png",
        "backgroundImage": "../design/avatar/icono-android/ic_launcher_background.png"
      }
    }
  }
}
```

Las capas de frente y fondo miden 432 px (108 dp a 4x); `ic_launcher_192.png` y `ic_launcher_round_192.png` sirven como respaldo para lanzadores antiguos.
