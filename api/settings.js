// Configuración de IA en la versión publicada. Sin estado: valida y devuelve lo que pide el navegador,
// que luego manda modelo y esfuerzo en cada llamada a /api/llm. La clave no se acepta desde el panel.
import { ESFUERZOS, cors, json, preflight, publico } from './_comun.js'

export function OPTIONS(request) {
  return preflight(request)
}

export function GET(request) {
  return json(publico(), 200, cors(request))
}

export async function POST(request) {
  const h = cors(request)
  const body = await request.json().catch(() => ({}))
  if (body.api_key || body.borrar_key) {
    return json({ detail: 'En la versión publicada la clave se configura en Vercel (ANTHROPIC_API_KEY), no desde el panel.' }, 400, h)
  }
  if (body.effort && !ESFUERZOS.includes(body.effort)) return json({ detail: 'Esfuerzo no válido' }, 400, h)
  return json(publico(body), 200, h)
}
