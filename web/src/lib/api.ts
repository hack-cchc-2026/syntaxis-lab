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
export async function api<T>(metodo: Metodo, ruta: string, cuerpo?: unknown, signal?: AbortSignal): Promise<T> {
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

async function autorizacion(): Promise<Record<string, string>> {
  const sesion = supabase ? (await supabase.auth.getSession()).data.session : null
  return sesion ? { Authorization: `Bearer ${sesion.access_token}` } : {}
}

async function revisar(respuesta: Response): Promise<Response> {
  if (respuesta.ok) return respuesta
  const error = await respuesta.json().catch(() => null)
  if (respuesta.status === 401) await supabase?.auth.signOut({ scope: 'local' })
  throw new ErrorApi(respuesta.status, error?.detail ?? null)
}

/** POST multipart (por ejemplo, un reporte con fotos). */
export async function apiFormulario<T>(ruta: string, formulario: FormData): Promise<T> {
  const respuesta = await fetch(`${API_URL}${ruta}`, {
    method: 'POST',
    headers: await autorizacion(),
    body: formulario,
    // Con mala señal no queda girando para siempre: a los 60 s avisa y se puede reintentar.
    signal: AbortSignal.timeout(60_000),
  })
  return (await (await revisar(respuesta)).json()) as T
}

/** Archivo protegido (una foto de evidencia) como URL local para <img>. */
export async function apiArchivo(ruta: string, signal?: AbortSignal): Promise<string> {
  const respuesta = await fetch(`${API_URL}${ruta}`, { headers: await autorizacion(), signal })
  return URL.createObjectURL(await (await revisar(respuesta)).blob())
}

/** Archivo para descargar: URL del blob y el nombre que propone la API (Content-Disposition). */
export async function apiDescarga(ruta: string): Promise<{ url: string; nombre: string | null }> {
  const respuesta = await revisar(await fetch(`${API_URL}${ruta}`, { headers: await autorizacion() }))
  const nombre = /filename="([^"]+)"/.exec(respuesta.headers.get('Content-Disposition') ?? '')?.[1] ?? null
  return { url: URL.createObjectURL(await respuesta.blob()), nombre }
}

/** Lee un text/event-stream con el token de la sesión; EventSource no permite cabeceras. */
export async function escucharEventos(
  ruta: string,
  alRecibir: (tipo: string, datos: unknown) => void,
  signal?: AbortSignal,
): Promise<void> {
  const respuesta = await revisar(await fetch(`${API_URL}${ruta}`, { headers: await autorizacion(), signal }))
  if (!respuesta.body) return
  const lector = respuesta.body.pipeThrough(new TextDecoderStream()).getReader()
  let pendiente = ''
  for (;;) {
    const { value, done } = await lector.read()
    if (done) break
    pendiente += value
    const bloques = pendiente.split('\n\n')
    pendiente = bloques.pop() ?? ''
    for (const bloque of bloques) {
      let tipo = 'message'
      let datos = ''
      for (const linea of bloque.split('\n')) {
        if (linea.startsWith('event: ')) tipo = linea.slice(7)
        else if (linea.startsWith('data: ')) datos += linea.slice(6)
      }
      alRecibir(tipo, datos ? JSON.parse(datos) : null)
    }
  }
}
