import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { readFileSync } from 'node:fs'

// Versión visible en la app: la de package.json, el número de compilación de la APK (RITO_BUILD) y el commit
const { version } = JSON.parse(readFileSync(new URL('./package.json', import.meta.url), 'utf8'))
const commit = (process.env.VERCEL_GIT_COMMIT_SHA || process.env.GITHUB_SHA || '').slice(0, 7)

// Una sola web: la que se publica en Vercel (y la que va dentro de la APK). No hay versión aparte de un solo archivo.
export default defineConfig({
  plugins: [tailwindcss(), react()],
  define: {
    'import.meta.env.VITE_VERSION': JSON.stringify(version),
    'import.meta.env.VITE_BUILD': JSON.stringify(process.env.RITO_BUILD || ''),
    'import.meta.env.VITE_COMMIT': JSON.stringify(commit),
  },
  server: { port: 5173, proxy: { '/api': 'http://localhost:8000', '/muestras': 'http://localhost:8000' } },
})
