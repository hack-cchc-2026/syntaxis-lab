import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { viteSingleFile } from 'vite-plugin-singlefile'
import { readFileSync } from 'node:fs'

// Versión visible en la app: la de package.json, el número de compilación de la APK (RITO_BUILD) y el commit
const { version } = JSON.parse(readFileSync(new URL('./package.json', import.meta.url), 'utf8'))
const commit = (process.env.VERCEL_GIT_COMMIT_SHA || process.env.GITHUB_SHA || '').slice(0, 7)

export default defineConfig(({ mode }) => ({
  plugins: mode === 'standalone' ? [tailwindcss(), react(), viteSingleFile()] : [tailwindcss(), react()],
  define: {
    'import.meta.env.VITE_STANDALONE': JSON.stringify(mode === 'standalone' ? '1' : ''),
    'import.meta.env.VITE_VERSION': JSON.stringify(version),
    'import.meta.env.VITE_BUILD': JSON.stringify(process.env.RITO_BUILD || ''),
    'import.meta.env.VITE_COMMIT': JSON.stringify(commit),
  },
  build: mode === 'standalone' ? { outDir: 'dist-standalone', assetsInlineLimit: 100000000 } : {},
  server: { port: 5173, proxy: { '/api': 'http://localhost:8000', '/muestras': 'http://localhost:8000' } },
}))
