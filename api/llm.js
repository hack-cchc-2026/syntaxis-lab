// Puente de streaming hacia Claude para la versión publicada en Vercel.
// Mismo contrato que POST /api/llm del backend Python: responde text/event-stream con eventos
// {type:'delta', text} (texto acumulado), {type:'done', text, meta} o {type:'error', message}.
import Anthropic from '@anthropic-ai/sdk'
import { CON_FALLBACK, cors, elegir, json, preflight } from './_comun.js'

export const config = { maxDuration: 300 }

const MAX_FOTOS = 8 // 4 fotos y 4 cuadros de un video
const MAX_DOCS = 2 // PDF por mensaje
const CADA_MS = 60 // cada cuánto se manda el texto acumulado al navegador

export function OPTIONS(request) {
  return preflight(request)
}

export async function POST(request) {
  const h = cors(request)
  const key = process.env.ANTHROPIC_API_KEY
  if (!key) return json({ detail: 'Sin API key: configura ANTHROPIC_API_KEY en el proyecto de Vercel.' }, 400, h)
  let body
  try {
    body = await request.json()
  } catch {
    return json({ detail: 'El cuerpo debe ser JSON.' }, 400, h)
  }
  const { system, user, history = [], images = [], documents = [] } = body
  if (typeof system !== 'string' || typeof user !== 'string') return json({ detail: 'Faltan system o user.' }, 400, h)
  const { model, effort } = elegir(body)
  const content = bloques(user, images, documents)
  const previos = (Array.isArray(history) ? history : []).filter(
    (m) => m && (m.role === 'user' || m.role === 'assistant'),
  )
  const params = {
    model,
    max_tokens: Math.min(Number(body.max_tokens) || 16000, 64000),
    system,
    thinking: { type: 'adaptive' },
    output_config: { effort },
    messages: [...previos, { role: 'user', content }],
  }
  const client = new Anthropic({ apiKey: key, maxRetries: 2, timeout: 180_000 })
  const enc = new TextEncoder()

  const stream = new ReadableStream({
    async start(ctrl) {
      const enviar = (o) => ctrl.enqueue(enc.encode(`data: ${JSON.stringify(o)}\n\n`))
      const t0 = Date.now()
      let acc = ''
      let ultimo = 0
      const correr = async (conFallback) => {
        const s = conFallback
          ? client.beta.messages.stream({ ...params, betas: ['server-side-fallback-2026-07-01'], fallbacks: 'default' })
          : client.messages.stream(params)
        s.on('text', (d) => {
          acc += d
          if (Date.now() - ultimo >= CADA_MS) {
            ultimo = Date.now()
            enviar({ type: 'delta', text: acc })
          }
        })
        return s.finalMessage()
      }
      try {
        let final
        try {
          final = await correr(CON_FALLBACK.has(model))
        } catch (e) {
          // La cuenta o el modelo no aceptan fallbacks: se reintenta sin ellos, si aún no salió texto
          if (!(e instanceof Anthropic.BadRequestError) || !/fallback/i.test(e.message) || acc) throw e
          final = await correr(false)
        }
        if (final.stop_reason === 'refusal') throw new Error('El modelo declinó la solicitud.')
        enviar({
          type: 'done',
          text: acc,
          meta: {
            modelo: final.model || model,
            esfuerzo: effort,
            segundos: Math.round((Date.now() - t0) / 100) / 10,
            tokens_entrada: final.usage?.input_tokens,
            tokens_salida: final.usage?.output_tokens,
          },
        })
      } catch (e) {
        enviar({ type: 'error', message: mensajeError(e, model) })
      }
      ctrl.close()
    },
  })
  return new Response(stream, {
    headers: { ...h, 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no' },
  })
}

export function mensajeError(e, model) {
  if (e instanceof Anthropic.AuthenticationError) return 'La API key configurada en Vercel no es válida.'
  if (e instanceof Anthropic.NotFoundError) return `El modelo ${model} no está disponible para esta key.`
  if (e instanceof Anthropic.RateLimitError) return 'Límite de uso de la API alcanzado; espera unos segundos.'
  if (e instanceof Anthropic.APIConnectionError) return 'No hay conexión con la API de Anthropic.'
  if (e instanceof Anthropic.APIError) return `Error de la API de Anthropic: ${e.message}`
  return e?.message || 'Error al consultar a Claude.'
}

// Contenido del mensaje: PDF primero, luego fotos (JPEG en base64) y al final el texto
export function bloques(user, images = [], documents = []) {
  const docs = (Array.isArray(documents) ? documents : [])
    .filter((d) => d && typeof d.data === 'string' && d.data)
    .slice(0, MAX_DOCS)
    .map((d) => ({
      type: 'document',
      source: { type: 'base64', media_type: 'application/pdf', data: d.data },
      ...(typeof d.nombre === 'string' && d.nombre ? { title: d.nombre.slice(0, 200) } : {}),
    }))
  const fotos = (Array.isArray(images) ? images : [])
    .filter((b) => typeof b === 'string' && b)
    .slice(0, MAX_FOTOS)
    .map((data) => ({ type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data } }))
  return docs.length || fotos.length ? [...docs, ...fotos, { type: 'text', text: user }] : user
}
