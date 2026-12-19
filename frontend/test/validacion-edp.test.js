// Validación del EDP (la corre el código): controles de valores, documentos exigidos y pedido al capataz.
import { beforeAll, describe, expect, it } from 'vitest'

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

describe('validación del EDP', () => {
  it('los valores calculados cuadran y cada partida tiene su estado', async () => {
    const v = await llamar('/api/edp/validacion', null, 'GET')
    for (const id of ['bruto', 'reajuste', 'retenciones', 'neto'])
      expect(v.controles.find((c) => c.id === id).estado).toBe('ok')
    expect(v.lineas.length).toBeGreaterThan(0)
    for (const l of v.lineas) {
      expect(['lista', 'observada', 'bloqueada']).toContain(l.estado)
      expect(l.checks.find((c) => c.id === 'pxq').estado).toBe('ok')
    }
    expect(v.resumen.documentos_faltantes).toBeGreaterThan(0)
  })

  it('pide los documentos faltantes al capataz y los marca recibidos cuando los manda', async () => {
    const { pedidos } = await llamar('/api/edp/pedir-todos')
    expect(pedidos).toBeGreaterThan(0)
    const s = await llamar('/api/state', null, 'GET')
    const pedido = s.pedidos[0]
    expect(pedido.estado).toBe('pedido')
    const chat = s.chats[`${pedido.cuadrilla}-D`]
    expect(chat.at(-1).texto).toMatch(/necesita|falta/)
    expect(chat.at(-1).texto).not.toMatch(/estado de pago|\$|monto/i)
    // oficina técnica carga el documento (modo simulado: se acepta)
    const fd = new FormData()
    fd.append('step_id', pedido.step_id)
    fd.append('archivo', new File(['%PDF-1.4'], 'protocolo.pdf', { type: 'application/pdf' }))
    const r = await llamar('/api/edp/documento', fd)
    expect(r.ok).toBe(true)
    const v = await llamar('/api/edp/validacion', null, 'GET')
    expect(v.lineas.flatMap((l) => l.documentos).some((d) => d.step === pedido.step_id)).toBe(false)
    const s2 = await llamar('/api/state', null, 'GET')
    expect(s2.pedidos.find((p) => p.step_id === pedido.step_id).estado).toBe('recibido')
  })

  it('cargar un documento del mandante baja la retención', async () => {
    const antes = await llamar('/api/edp/validacion', null, 'GET')
    const falta = antes.cumplimiento.find((d) => d.estado === 'falta')
    const fd = new FormData()
    fd.append('cumplimiento_id', falta.id)
    fd.append('archivo', new File(['%PDF-1.4'], 'f30.pdf', { type: 'application/pdf' }))
    await llamar('/api/edp/documento', fd)
    const despues = await llamar('/api/edp/validacion', null, 'GET')
    expect(despues.resumen.retenido_documentos).toBeLessThan(antes.resumen.retenido_documentos)
  })
})
