import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { viteSingleFile } from 'vite-plugin-singlefile'

export default defineConfig(({ mode }) => ({
  plugins: mode === 'standalone' ? [tailwindcss(), react(), viteSingleFile()] : [tailwindcss(), react()],
  define: { 'import.meta.env.VITE_STANDALONE': JSON.stringify(mode === 'standalone' ? '1' : '') },
  build: mode === 'standalone' ? { outDir: 'dist-standalone', assetsInlineLimit: 100000000 } : {},
  server: { port: 5173, proxy: { '/api': 'http://localhost:8000', '/muestras': 'http://localhost:8000' } },
}))
