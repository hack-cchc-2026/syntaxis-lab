import { supabase } from './supabase'

export const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

/** Error de la API con su código HTTP y el detalle que devolvió FastAPI. */
export class ErrorApi extends Error {
  readonly status: number
  readonly detalle: unknown

  constructor(status: number, detalle: unknown) {
    super(`La API respondió ${status}`)
    this.status = status
    this.detalle = detalle
  }

  /** Código del 403 de acceso ("sin_acceso" o "sin_permiso"), si lo hay. */
  get codigo(): string | undefined {
    const d = this.detalle as { codigo?: unknown } | null
    return typeof d?.codigo === 'string' ? d.codigo : undefined
  }
}

/** GET a la API con el token de la sesión. Un 401 cierra la sesión (vuelve al ingreso). */
export async function apiGet<T>(ruta: string, signal?: AbortSignal): Promise<T> {
  const sesion = supabase ? (await supabase.auth.getSession()).data.session : null
  const respuesta = await fetch(`${API_URL}${ruta}`, {
    signal,
    headers: sesion ? { Authorization: `Bearer ${sesion.access_token}` } : {},
  })
  if (!respuesta.ok) {
    const cuerpo = await respuesta.json().catch(() => null)
    if (respuesta.status === 401) {
      await supabase?.auth.signOut({ scope: 'local' })
    }
    throw new ErrorApi(respuesta.status, cuerpo?.detail ?? null)
  }
  return (await respuesta.json()) as T
}
