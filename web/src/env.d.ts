/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** URL de la API FastAPI, por ejemplo http://127.0.0.1:8000 */
  readonly VITE_API_URL?: string
  readonly VITE_SUPABASE_URL?: string
  readonly VITE_SUPABASE_PUBLISHABLE_KEY?: string
  /** Heredada: si falta la publishable key se usa la anon key. */
  readonly VITE_SUPABASE_ANON_KEY?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
