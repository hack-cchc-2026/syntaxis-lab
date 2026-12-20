// Demo 2 (avance completo, faltan documentos): Rito busca en lo ya cargado, pide el resto al capataz de la demo con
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
  it('hay un capataz por escenario, del turno día', async () => {
    const s = await llamar('/api/state', null, 'GET')
    expect(s.escenarios.fisico).toMatchObject({ capataz: 'C4-D', capataz_nombre: 'Ana Muñoz' })
    expect(s.escenarios.documentos).toMatchObject({ capataz: 'C2-D', capataz_nombre: 'Pedro Soto' })
  })

  it('el reporte pendiente de cada demo es de su capataz y el rechazo le llega a su chat', async () => {
    for (const [id, chat] of [
      ['fisico', 'C4-D'],
      ['documentos', 'C2-D'],
    ]) {
      await llamar('/api/escenario', { id })
      let s = await llamar('/api/state', null, 'GET')
      const pend = s.evidencias.filter((e) => e.estado === 'pendiente')
      expect(pend.map((e) => e.chat)).toEqual([chat])
      await llamar(`/api/validacion/${pend[0].id}`, { accion: 'rechazar', motivo: 'Falta la guía de despacho' })
      s = await llamar('/api/state', null, 'GET')
      expect(s.chats[chat].at(-1).texto).toMatch(/no validó.*Falta la guía de despacho/)
    }
  })

  it('la demo 2 tiene el avance completo y solo faltan documentos', async () => {
    await llamar('/api/escenario', { id: 'documentos' })
    const v = await llamar('/api/edp/validacion', null, 'GET')
    expect(v.resumen.avance_faltante).toEqual([])
    expect(v.resumen.documentos_faltantes).toBe(2)
    expect(v.resumen.emitible).toBe(false)
  })

  it('busca primero en lo ya cargado y pide el resto a Pedro Soto, con botones en su chat', async () => {
    const r = await llamar('/api/edp/conseguir-documentos')
    expect(r.encontrados).toBe(1)
    expect(r.pedidos).toBe(1)
    const s = await llamar('/api/state', null, 'GET')
    expect(s.pedidos.find((p) => p.step_id === 'IWP-211-S5').estado).toBe('encontrado')
    const abiertos = s.pedidos.filter((p) => p.estado === 'pedido')
    expect(abiertos.map((p) => p.step_id)).toEqual(['IWP-212-S4'])
    // a cualquier hora el pedido va al capataz del escenario (turno día)
    expect(abiertos[0]).toMatchObject({ chat: 'C2-D', capataz: 'Pedro Soto' })
    const msg = s.chats['C2-D'].at(-1)
    expect(msg.tipo).toBe('pedido')
    expect(msg.pedidos.map((d) => d.step_id)).toContain('IWP-212-S4')
    for (const t of textosDeRito(s)) expect(t).not.toMatch(PROHIBIDO)
  })

  it('si no llega, recuerda al capataz y después lo deja en la bandeja de oficina técnica', async () => {
    const r1 = await llamar('/api/edp/seguimiento', { forzar: true })
    expect(r1.hechos.join(' ')).toMatch(/recordé/)
    let s = await llamar('/api/state', null, 'GET')
    const p = s.pedidos.find((x) => x.step_id === 'IWP-212-S4')
    expect(p.recordatorios).toBe(1)
    expect(s.chats[p.chat].at(-1).texto).toMatch(/te recuerdo/)
    const r2 = await llamar('/api/edp/seguimiento', { forzar: true })
    expect(r2.hechos.join(' ')).toMatch(/Escalé.*oficina técnica/)
    s = await llamar('/api/state', null, 'GET')
    expect(s.pedidos.find((x) => x.step_id === 'IWP-212-S4').escalado).toBe(true)
    // no se le escribe a ningún otro capataz
    expect(s.chats['C2-N'].filter((m) => m.tipo === 'pedido')).toEqual([])
    expect(s.chats['C2-D'].at(-1).texto).toMatch(/oficina técnica/)
    for (const t of textosDeRito(s)) expect(t).not.toMatch(PROHIBIDO)
  })

  it('Pedro responde con el botón, Rito lo revisa, cierra el pedido y el EDP queda listo para emitir', async () => {
    const fd = new FormData()
    fd.append('cuadrilla', 'C2')
    fd.append('turno', 'D')
    fd.append('pedido', 'IWP-212-S4')
    fd.append('texto', 'Te mando el protocolo')
    fd.append('adjuntos', new File(['%PDF-1.4'], 'topo.pdf', { type: 'application/pdf' }))
    await llamar('/api/evidencia', fd)
    const s = await llamar('/api/state', null, 'GET')
    expect(s.pedidos.find((x) => x.step_id === 'IWP-212-S4').estado).toBe('recibido')
    expect(s.chats['C2-D'].at(-1).texto).toMatch(/pedido queda cerrado/)
    const v = await llamar('/api/edp/validacion', null, 'GET')
    expect(v.resumen.documentos_faltantes).toBe(0)
    expect(v.resumen.emitible).toBe(true)
  })
})
