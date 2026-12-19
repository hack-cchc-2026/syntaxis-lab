import React from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'
import './index.css'

// Etiqueta las celdas de tablas .stack para la vista móvil
new MutationObserver(() => {
  for (const c of document.querySelectorAll('.stack td:not([data-l])')) {
    let i = 0, p = c
    while ((p = p.previousElementSibling)) i += p.colSpan
    c.dataset.l = c.closest('table').rows[0].cells[i]?.textContent || ''
  }
}).observe(document, { childList: true, subtree: true })

const render = () => createRoot(document.getElementById('root')).render(<App />)
// La lógica de la app corre en el navegador (src/standalone/api.js) y pide Claude a /api/llm: en Vercel, las funciones
// de api/; en local con Docker, el backend Python. La API key nunca llega al navegador.
import('./standalone/api.js').then(async (m) => { await m.install({ server: true }); render() })

// Web instalable (PWA): el service worker solo corre en la versión compilada servida por HTTP,
// no dentro de la app Android, que ya trae sus archivos.
const nativa = window.Capacitor?.isNativePlatform?.()
if (import.meta.env.PROD && !nativa && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => navigator.serviceWorker.register('/sw.js').catch(() => {}))
}
