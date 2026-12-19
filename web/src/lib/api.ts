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

type Metodo = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'

/** Llamada a la API con el token de la sesión. Un 401 cierra la sesión (vuelve al ingreso). */
export async function api<T>(
  metodo: Metodo,
  ruta: string,
  cuerpo?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  const sesion = supabase ? (await supabase.auth.getSession()).data.session : null
  const headers: Record<string, string> = {}
  if (sesion) headers.Authorization = `Bearer ${sesion.access_token}`
  if (cuerpo !== undefined) headers['Content-Type'] = 'application/json'
  const respuesta = await fetch(`${API_URL}${ruta}`, {
    method: metodo,
    signal,
    headers,
    body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
  })
  if (!respuesta.ok) {
    const error = await respuesta.json().catch(() => null)
    if (respuesta.status === 401) {
      await supabase?.auth.signOut({ scope: 'local' })
    }
    throw new ErrorApi(respuesta.status, error?.detail ?? null)
  }
  return (await respuesta.json()) as T
}

/** GET a la API con el token de la sesión. */
export function apiGet<T>(ruta: string, signal?: AbortSignal): Promise<T> {
  return api<T>('GET', ruta, undefined, signal)
}

/** Errores por campo de un 422 (lista) o de un 409 (un campo), para mostrarlos junto a él. */
export function erroresPorCampo(error: unknown): Record<string, string> {
  if (!(error instanceof ErrorApi)) return {}
  const detalle = error.detalle
  const errores: Record<string, string> = {}
  if (Array.isArray(detalle)) {
    for (const d of detalle as { campo?: string; mensaje?: string }[]) {
      if (d.campo !== undefined && d.mensaje && !(d.campo in errores)) errores[d.campo] = d.mensaje
    }
  } else if (detalle && typeof detalle === 'object') {
    const d = detalle as { campo?: string; mensaje?: string }
    if (d.campo && d.mensaje) errores[d.campo] = d.mensaje
  }
  return errores
}

/** Mensaje general para mostrar cuando el error no es de un campo. */
export function mensajeDeError(error: unknown): string {
  if (error instanceof ErrorApi) {
    const d = error.detalle as { mensaje?: string } | string | null
    if (typeof d === 'string') return d
    if (d && typeof d === 'object' && 'mensaje' in d && d.mensaje) return d.mensaje
    if (error.status === 403) return 'Tu rol no permite esta acción.'
    if (error.status === 404) return 'El registro ya no existe.'
  }
  return 'No pudimos completar la acción. Revisa tu conexión e intenta de nuevo.'
}
