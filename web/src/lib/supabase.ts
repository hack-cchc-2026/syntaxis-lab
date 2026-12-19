import { createClient, type SupabaseClient } from '@supabase/supabase-js'

const url = import.meta.env.VITE_SUPABASE_URL
// Clave publicable (sb_publishable_...); la anon key heredada sigue sirviendo.
const clave = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY || import.meta.env.VITE_SUPABASE_ANON_KEY

/** null si falta configurar web/.env.local (la interfaz lo avisa). */
export const supabase: SupabaseClient | null = url && clave ? createClient(url, clave) : null
