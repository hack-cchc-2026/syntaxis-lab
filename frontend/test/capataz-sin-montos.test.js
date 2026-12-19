// RF-ROL-07 / RF-MOV-11: el capataz nunca ve montos ni el estado de pago.
// Recorre el flujo del capataz en modo simulado (sin IA) y revisa todo lo que llega a sus chats.
import { beforeAll, describe, expect, it } from 'vitest'

const PROHIBIDO = /\$|\bMM\b|\bEDP\b|estado de pago|cobr|monto|millones|pesos/i
let api

beforeAll(async () => {
  // La lógica de la demo corre en el navegador: le damos lo mínimo de window
  globalThis.window = Object.assign(new EventTarget(), { fetch: async () => new Response('{}') })
  const m = await import('../src/standalone/api.js')
  await m.install({ server: false })
  const llamar = async (ruta, body, metodo = 'POST') => {
    const opts = { method: metodo }
    if (body instanceof FormData) opts.body = body
    else if (body) { opts.body = JSON.stringify(body); opts.headers = { 'Content-Type': 'application/json' } }
    const r = await window.fetch(ruta, opts)
    const j = await r.json()
    if (!r.ok) throw new Error(`${ruta}: ${j.detail}`)
    return j
  }
  api = { llamar, estado: () => llamar('/api/state', null, 'GET') }
})

const reporte = (texto, cuadrilla = 'C1', turno = 'D') => {
  const fd = new FormData()
  fd.append('cuadrilla', cuadrilla); fd.append('turno', turno); fd.append('texto', texto)
  return api.llamar('/api/evidencia', fd)
}

function textosDelCapataz(s) {
  return Object.values(s.chats).flat().filter((m) => m.de !== 'capataz').flatMap((m) => [
    m.texto, m.estado, ...(m.sugerencias || []),
    ...(m.alternativas || []).flatMap((a) => [a.nombre, a.motivo]),
    ...(m.botones || []).map((b) => b.texto),
    m.card && JSON.stringify(m.card),
  ]).filter(Boolean)
}

describe('el capataz no ve montos ni el estado de pago', () => {
  it('saludos y reportes previos', async () => {
    const malos = textosDelCapataz(await api.estado()).filter((t) => PROHIBIDO.test(t))
    expect(malos).toEqual([])
  })

  it('flujo completo: avance, lluvia, alternativa, pedido de respaldo, validación y resumen de la mañana', async () => {
    await reporte('listas las vigas del eje B izadas')
    await reporte('No pudimos avanzar hoy por lluvia')
    let s = await api.estado()
    const conAlternativas = s.chats['C1-D'].findLast((m) => m.alternativas?.length)
    expect(conAlternativas).toBeTruthy()
    for (const a of conAlternativas.alternativas) expect(a.motivo).not.toMatch(PROHIBIDO)
    await api.llamar('/api/cnc/alternativa', { ev: conAlternativas.ev, step_id: conAlternativas.alternativas.at(-1).step_id })
    await reporte('No pudimos avanzar hoy por lluvia', 'C2', 'D')
    s = await api.estado()
    const otra = s.chats['C2-D'].findLast((m) => m.alternativas?.length)
    const doc = otra?.alternativas.find((a) => /^Completar/.test(a.nombre))
    if (doc) await api.llamar('/api/cnc/alternativa', { ev: otra.ev, step_id: doc.step_id })
    const faltante = s.edp.faltantes?.[0]
    if (faltante) await api.llamar('/api/edp/pedir-respaldo', { step_id: faltante.step })
    const pendiente = s.evidencias?.find((e) => e.estado === 'pendiente') || (await api.estado()).bandeja?.find?.((b) => b.estado === 'pendiente')
    if (pendiente?.id) await api.llamar(`/api/validacion/${pendiente.id}`, { accion: 'confirmar' })
    await api.llamar('/api/manana', {})
    s = await api.estado()
    const malos = textosDelCapataz(s).filter((t) => PROHIBIDO.test(t))
    expect(malos).toEqual([])
  })

  it('la tarjeta de tarea del chat no trae el monto', async () => {
    const s = await api.estado()
    const cards = Object.values(s.chats).flat().map((m) => m.card).filter(Boolean)
    expect(cards.length).toBeGreaterThan(0)
    for (const c of cards) expect(c).not.toHaveProperty('monto')
  })
})
