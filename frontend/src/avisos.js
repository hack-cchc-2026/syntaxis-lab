// Avisos al capataz cuando Rito le escribe desde oficina técnica (por ejemplo, un pedido de documentos).
// En la APK es una notificación del sistema (plugin de notificaciones locales de Capacitor); en la web,
// vibración y, si el navegador ya dio permiso y la pestaña no está a la vista, una notificación del navegador.
const NATIVA = Boolean(window.Capacitor?.isNativePlatform?.())
let plugin = null
const cargar = async () => (plugin ||= (await import('@capacitor/local-notifications')).LocalNotifications)

// Pide permiso una vez al abrir la app (Android 13 o superior lo exige para mostrar notificaciones)
export async function prepararAvisos(alTocar) {
  if (!NATIVA) return
  try {
    const n = await cargar()
    const p = await n.checkPermissions()
    if (p.display !== 'granted') await n.requestPermissions()
    await n.addListener('localNotificationActionPerformed', (a) => alTocar?.(a.notification?.extra?.chat))
  } catch {
    // sin plugin o sin permiso: queda el aviso dentro de la app
  }
}

export async function avisarCapataz({ titulo, cuerpo, chat }) {
  try {
    navigator.vibrate?.([150, 80, 150])
  } catch {
    // sin vibración
  }
  try {
    if (NATIVA) {
      const n = await cargar()
      await n.schedule({
        notifications: [{ id: Math.floor(Math.random() * 2e9), title: titulo, body: cuerpo, extra: { chat } }],
      })
    } else if ('Notification' in window && Notification.permission === 'granted' && document.hidden) {
      new Notification(titulo, { body: cuerpo })
    }
  } catch {
    // la notificación es un extra: el mensaje ya está en el chat
  }
}
