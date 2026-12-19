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
// La lógica de la demo corre en el navegador (src/standalone/api.js).
// Versión publicable: Claude con la cuenta de quien abre la página.
// Con Docker: Claude vía el backend Python (/api/llm), que guarda la API key y hace streaming.
import('./standalone/api.js').then(async (m) => { await m.install({ server: !import.meta.env.VITE_STANDALONE }); render() })
