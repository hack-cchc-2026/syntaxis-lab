// Demo 2 (avance completo, faltan documentos): Rito busca en lo ya cargado, pide el resto al capataz del turno con
// un mensaje y botones en su chat, revisa lo que llega, cierra el pedido y hace seguimiento. Nunca menciona montos.
import { beforeAll, describe, expect, it } from 'vitest'

const PROHIBIDO = /\$|\bMM\b|\bEDP\b|estado de pago|cobr|monto|millones|pesos/i
let llamar
beforeAll(async () => {
  globalThis.window = Object.assign(new EventTarget(), { fetch: async () => new Response('{}') })
  const m = await import('../src/standalone/api.js')
  await m.install({ server: false })
  llamar = async (ruta, body, metodo = 'POST') => {
    const opts = { method: metodo }
    if (body instanceof FormData) opts.body = body
    else if (body) opts.body = JSON.stringify(body)
    const r = await window.fetch(ruta, opts)
    const j = await r.json()
    if (!r.ok) throw new Error(`${ruta}: ${j.detail}`)
    return j
  }
})
const textosDeRito = (s) =>
  Object.values(s.chats)
    .flat()
    .filter((m) => m.de === 'agente')
    .map((m) => m.texto || '')

describe('Rito consigue los documentos que faltan', () => {
  it('la demo 2 tiene el avance completo y solo faltan documentos', async () => {
    await llamar('/api/escenario', { id: 'documentos' })
    const v = await llamar('/api/edp/validacion', null, 'GET')
    expect(v.resumen.avance_faltante).toEqual([])
    expect(v.resumen.documentos_faltantes).toBe(3)
    expect(v.resumen.emitible).toBe(false)
  })

  it('busca primero en lo ya cargado y pide el resto al capataz del turno, con botones en su chat', async () => {
    const r = await llamar('/api/edp/conseguir-documentos')
    expect(r.encontrados).toBe(1)
    expect(r.pedidos).toBe(2)
    const s = await llamar('/api/state', null, 'GET')
    expect(s.pedidos.find((p) => p.step_id === 'IWP-211-S5').estado).toBe('encontrado')
    const abiertos = s.pedidos.filter((p) => p.estado === 'pedido')
    expect(abiertos.map((p) => p.step_id).sort()).toEqual(['IWP-212-S4', 'IWP-223-S3'])
    for (const p of abiertos) {
      expect(p.capataz).toBeTruthy()
      const msg = s.chats[p.chat].at(-1)
      expect(msg.tipo).toBe('pedido')
      expect(msg.pedidos.map((d) => d.step_id)).toContain(p.step_id)
    }
    for (const t of textosDeRito(s)) expect(t).not.toMatch(PROHIBIDO)
  })

  it('el capataz responde con el botón, Rito lo revisa y cierra el pedido', async () => {
    let s = await llamar('/api/state', null, 'GET')
    const p = s.pedidos.find((x) => x.step_id === 'IWP-223-S3')
    const [cuadrilla, turno] = p.chat.split('-')
    const fd = new FormData()
    fd.append('cuadrilla', cuadrilla)
    fd.append('turno', turno)
    fd.append('pedido', p.step_id)
    fd.append('texto', 'Te mando el reporte')
    fd.append('adjuntos', new File(['%PDF-1.4'], 'end.pdf', { type: 'application/pdf' }))
    await llamar('/api/evidencia', fd)
    s = await llamar('/api/state', null, 'GET')
    expect(s.pedidos.find((x) => x.step_id === 'IWP-223-S3').estado).toBe('recibido')
    expect(s.steps.find((x) => x.id === 'IWP-223-S3').docs).toContain('Reporte de END')
    expect(s.chats[p.chat].at(-1).texto).toMatch(/pedido queda cerrado/)
  })

  it('si no llega, recuerda al capataz y después se lo pide al otro turno y avisa a oficina técnica', async () => {
    const r1 = await llamar('/api/edp/seguimiento', { forzar: true })
    expect(r1.hechos.join(' ')).toMatch(/recordé/)
    let s = await llamar('/api/state', null, 'GET')
    const p = s.pedidos.find((x) => x.step_id === 'IWP-212-S4')
    expect(p.recordatorios).toBe(1)
    expect(s.chats[p.chat].at(-1).texto).toMatch(/te recuerdo/)
    const r2 = await llamar('/api/edp/seguimiento', { forzar: true })
    expect(r2.hechos.join(' ')).toMatch(/Escalé/)
    s = await llamar('/api/state', null, 'GET')
    const p2 = s.pedidos.find((x) => x.step_id === 'IWP-212-S4')
    expect(p2.escalado).toBe(true)
    expect(p2.otro).toBeTruthy()
    for (const t of textosDeRito(s)) expect(t).not.toMatch(PROHIBIDO)
  })

  it('con el último documento el EDP queda listo para emitir', async () => {
    let s = await llamar('/api/state', null, 'GET')
    const p = s.pedidos.find((x) => x.step_id === 'IWP-212-S4')
    const [cuadrilla, turno] = p.chat.split('-')
    const fd = new FormData()
    fd.append('cuadrilla', cuadrilla)
    fd.append('turno', turno)
    fd.append('pedido', p.step_id)
    fd.append('adjuntos', new File(['%PDF-1.4'], 'topo.pdf', { type: 'application/pdf' }))
    await llamar('/api/evidencia', fd)
    const v = await llamar('/api/edp/validacion', null, 'GET')
    expect(v.resumen.documentos_faltantes).toBe(0)
    expect(v.resumen.emitible).toBe(true)
  })
})
