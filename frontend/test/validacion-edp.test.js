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

// Reporta un avance desde el chat del capataz (modo simulado). El PDF adjunto cuenta como respaldo, igual que una foto.
async function reportar(cuadrilla, texto) {
  const fd = new FormData()
  fd.append('cuadrilla', cuadrilla)
  fd.append('turno', 'D')
  fd.append('texto', texto)
  fd.append('adjuntos', new File(['%PDF-1.4'], 'respaldo.pdf', { type: 'application/pdf' }))
  await llamar('/api/evidencia', fd)
  const s = await llamar('/api/state', null, 'GET')
  return { s, ev: s.evidencias.at(-1), msg: s.chats[`${cuadrilla}-D`].at(-1) }
}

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
  })

  it('la semilla trae toda la documentación y solo falta el avance físico de las luminarias', async () => {
    const v = await llamar('/api/edp/validacion', null, 'GET')
    expect(v.resumen.documentos_faltantes).toBe(0)
    expect(v.resumen.retenido_documentos).toBe(0)
    expect(v.cumplimiento.every((d) => d.estado === 'ok')).toBe(true)
    expect(v.resumen.emitible).toBe(false)
    expect(v.resumen.avance_faltante.map((a) => a.step)).toEqual(['IWP-132-S1'])
    const bloqueadas = v.lineas.filter((l) => l.estado === 'bloqueada')
    expect(bloqueadas.map((l) => l.codigo)).toEqual(['EL-02'])
    expect(bloqueadas[0].checks.find((c) => c.id === 'fisico').estado).toBe('bloq')
  })

  it('el capataz reporta las luminarias con respaldo y el EDP queda listo para emitir', async () => {
    const { ev, msg } = await reportar('C4', 'terminamos la instalación de luminarias del techo')
    expect(ev.step_id).toBe('IWP-132-S1')
    expect(ev.estado).toBe('validada')
    expect(msg.texto).not.toMatch(/estado de pago|\$|monto|EDP/i)
    const v = await llamar('/api/edp/validacion', null, 'GET')
    expect(v.resumen.emitible).toBe(true)
    expect(v.resumen.motivos).toEqual([])
    const l = v.lineas.find((x) => x.codigo === 'EL-02')
    expect(l.estado).toBe('lista')
    expect(l.monto).toBeGreaterThan(0)
  })

  it('la carpeta del EDP trae el PDF, los documentos de las partidas y los del mandante', async () => {
    const { edpZip } = await import('../src/edpZip.js')
    const { unzipSync } = await import('fflate')
    const s = await llamar('/api/state', null, 'GET')
    const zip = unzipSync(new Uint8Array(await (await edpZip(s)).arrayBuffer()))
    const nombres = Object.keys(zip)
    const base = `EDP-${s.edp.numero}-${s.proyecto.codigo}`
    expect(nombres).toContain(`${base}/${base}.pdf`)
    expect(nombres).toContain(`${base}/LEEME.txt`)
    expect(nombres.filter((n) => n.includes('/cumplimiento/'))).toHaveLength(s.validacion.cumplimiento.length)
    const exigidos = s.edp.lineas.flatMap((l) => l.respaldos.flatMap((r) => r.docs))
    expect(exigidos.length).toBeGreaterThan(0)
    expect(nombres.filter((n) => n.includes('/documentos/'))).toHaveLength(exigidos.length)
    for (const n of nombres.filter((x) => x.endsWith('.pdf')))
      expect(new TextDecoder().decode(zip[n].slice(0, 5))).toBe('%PDF-')
  })

  it('un avance que exige protocolo sin el documento bloquea el EDP y se le pide al capataz', async () => {
    const { ev } = await reportar('C1', 'terminamos el apernado y torque de las vigas del eje B')
    expect(ev.estado).toBe('validada')
    let v = await llamar('/api/edp/validacion', null, 'GET')
    expect(v.resumen.documentos_faltantes).toBeGreaterThan(0)
    expect(v.resumen.emitible).toBe(false)
    const { pedidos } = await llamar('/api/edp/pedir-todos')
    expect(pedidos).toBeGreaterThan(0)
    const s = await llamar('/api/state', null, 'GET')
    const pedido = s.pedidos.find((p) => p.step_id === ev.step_id)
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
    v = await llamar('/api/edp/validacion', null, 'GET')
    expect(v.lineas.flatMap((l) => l.documentos).some((d) => d.step === pedido.step_id)).toBe(false)
    expect(v.resumen.emitible).toBe(true)
    const s2 = await llamar('/api/state', null, 'GET')
    expect(s2.pedidos.find((p) => p.step_id === pedido.step_id).estado).toBe('recibido')
  })
})
