// RF-MOV-03: la foto es sugerida, no obligatoria. Si el capataz dice qué hizo, Rito lo anota igual
// (queda para que el supervisor lo valide) y le sugiere la foto, sin montos.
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

describe('reporte del capataz sin foto', () => {
  it('se anota, queda para oficina técnica y Rito sugiere la foto', async () => {
    const fd = new FormData()
    fd.append('cuadrilla', 'C1')
    fd.append('turno', 'D')
    fd.append('texto', 'trabajamos en el montaje de vigas del eje B, vamos en 80%')
    await llamar('/api/evidencia', fd)
    const s = await llamar('/api/state', null, 'GET')
    const ev = s.evidencias.at(-1)
    expect(ev.resultado).toBe('marcada')
    expect(ev.con_respaldo).toBe(false)
    expect(ev.estado).toBe('pendiente')
    expect(ev.razon).toMatch(/sin foto/i)
    const msg = s.chats['C1-D'].at(-1)
    expect(msg.texto).toMatch(/Anotado/)
    expect(msg.texto).toMatch(/foto/)
    expect(msg.card.estado).toBe('pendiente')
    for (const t of [msg.texto, msg.estado, ...(msg.sugerencias || [])]) expect(t).not.toMatch(PROHIBIDO)
  })

  it('la planificación muestra en vivo lo reportado y el EDP sigue con lo validado', async () => {
    const s = await llamar('/api/state', null, 'GET')
    const ev = s.evidencias.at(-1)
    const st = s.steps.find((x) => x.id === ev.step_id)
    expect(st.reportado).toBeGreaterThan(st.avance)
    const iwp = s.rollup.iwp[st.iwp]
    expect(iwp.reportado).toBeGreaterThan(iwp.fisico)
    expect(s.rollup.proyecto.reportado).toBeGreaterThan(s.rollup.proyecto.fisico)
  })
})
