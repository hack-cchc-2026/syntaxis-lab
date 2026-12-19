// Lo que dice el mandante llega a oficina técnica para gestionarlo (lo resuelve o se lo pide al capataz) y Rito
// aprende de cada comentario. Además, las fotos del capataz quedan asociadas a su IWP para verlas en el BIM.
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
const estado = () => llamar('/api/state', null, 'GET')

describe('oficina técnica gestiona lo que dice el mandante', () => {
  it('un pedido de respaldo queda en la bandeja, sin escribirle solo al capataz, y Rito aprende la lección', async () => {
    let s = await estado()
    const l = s.edp.lineas.find((x) => x.monto > 0 && x.respaldos.length)
    const antes = s.bandeja_total,
      pedidos = s.pedidos.length
    const r = await llamar(`/api/edp/linea/${l.codigo}`, {
      accion: 'respaldo',
      comentario: 'Falta la foto de la placa de anclaje',
    })
    expect(r.leccion).toMatchObject({ partida: l.codigo, comentario: 'Falta la foto de la placa de anclaje' })
    s = await estado()
    expect(s.mandante_por_gestionar.map((x) => x.codigo)).toEqual([l.codigo])
    expect(s.bandeja_total).toBe(antes + 1)
    expect(s.pedidos.length).toBe(pedidos) // decide oficina técnica, no se pide solo
    expect(s.lecciones.at(-1)).toMatchObject({ id: r.leccion.id, nueva: true })
  })

  it('se lo pide al capataz, llega el respaldo y oficina técnica reenvía la partida con su respuesta', async () => {
    let s = await estado()
    const { codigo } = s.mandante_por_gestionar[0]
    const x = await llamar(`/api/edp/gestion/${codigo}`, { como: 'capataz' })
    s = await estado()
    expect(s.mandante_por_gestionar).toEqual([]) // queda esperando al capataz
    const g = s.edp.lineas.find((l) => l.codigo === codigo).revision.gestion
    const p = s.pedidos.find((y) => y.step_id === g.step && y.estado === 'pedido')
    expect(p.capataz).toBe(x.a[0].capataz)
    for (const m of s.chats[p.chat].filter((y) => y.de === 'agente')) expect(m.texto || '').not.toMatch(PROHIBIDO)
    const [c, t] = p.chat.split('-')
    const fd = new FormData()
    fd.append('cuadrilla', c)
    fd.append('turno', t)
    fd.append('pedido', g.step)
    fd.append('adjuntos', new File(['%PDF-1.4'], 'respaldo.pdf', { type: 'application/pdf' }))
    await llamar('/api/evidencia', fd)
    s = await estado()
    expect(s.mandante_por_gestionar).toMatchObject([{ codigo, llego: true }])
    await llamar(`/api/edp/gestion/${codigo}`, { como: 'reenviar', respuesta: 'Adjuntamos la foto de la placa' })
    s = await estado()
    expect(s.mandante_por_gestionar).toEqual([])
    expect(s.edp.lineas.find((l) => l.codigo === codigo).revision).toMatchObject({
      estado: 'pendiente',
      respuesta_ot: 'Adjuntamos la foto de la placa',
      anterior: { estado: 'respaldo', comentario: 'Falta la foto de la placa de anclaje' },
    })
  })

  it('la observación del mandante se ve, se da por vista y el agente financiero la usa antes del corte', async () => {
    let s = await estado()
    const l = s.edp.lineas.filter((x) => x.monto > 0).at(-1)
    const { leccion } = await llamar(`/api/edp/linea/${l.codigo}`, {
      accion: 'observada',
      comentario: 'El protocolo viene sin timbre',
    })
    s = await estado()
    expect(s.mandante_por_gestionar).toMatchObject([
      { codigo: l.codigo, estado: 'observada', comentario: 'El protocolo viene sin timbre' },
    ])
    await llamar(`/api/edp/gestion/${l.codigo}`, { como: 'visto' })
    s = await estado()
    expect(s.mandante_por_gestionar).toEqual([])
    const a = await llamar('/api/edp/generar')
    expect(a.alertas.some((x) => x.leccion === leccion.id && x.partida === l.codigo)).toBe(true)
  })
})

describe('lecciones del mandante', () => {
  it('repetir un comentario conserva su lección y uno nuevo no repite id', async () => {
    const s = await estado()
    const [a, b] = s.edp.lineas.filter((x) => x.monto > 0)
    const l1 = (await llamar(`/api/edp/linea/${a.codigo}`, { accion: 'observada', comentario: 'Falta firma del ITO' }))
      .leccion
    const l2 = (await llamar(`/api/edp/linea/${b.codigo}`, { accion: 'observada', comentario: 'Fotos sin fecha' }))
      .leccion
    const l1b = (await llamar(`/api/edp/linea/${a.codigo}`, { accion: 'observada', comentario: 'Falta firma del ITO' }))
      .leccion
    const l3 = (
      await llamar(`/api/edp/linea/${b.codigo}`, { accion: 'respaldo', comentario: 'Falta el plano as built' })
    ).leccion
    expect(l1b.id).toBe(l1.id)
    const ids = (await estado()).lecciones.map((x) => x.id)
    expect(new Set(ids).size).toBe(ids.length)
    expect([l1.id, l2.id, l3.id]).toEqual(expect.arrayContaining(ids.slice(-3)))
  })
})

describe('fotos del capataz en el BIM', () => {
  it('cada foto queda en el IWP de su tarea', async () => {
    const s = await estado()
    const iwps = Object.keys(s.fotos_iwp)
    expect(iwps.length).toBeGreaterThan(0)
    for (const k of iwps) {
      expect(s.rollup.iwp[k]).toBeTruthy()
      for (const f of s.fotos_iwp[k]) expect(f).toMatchObject({ url: expect.any(String), capataz: expect.any(String) })
    }
  })
})
