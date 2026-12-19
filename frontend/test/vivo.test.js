// Avances en vivo: el parche lleva solo lo cambiado y deja el otro dispositivo igual al que lo mandó.
import { describe, expect, it } from 'vitest'
import { aplicarParche, desempacar, empacar, instantanea, parche } from '../src/standalone/vivo.js'

const clonar = (x) => JSON.parse(JSON.stringify(x))
const base = () => ({
  steps: [
    { id: 'A-S1', avance: 0.2 },
    { id: 'A-S2', avance: 0 },
  ],
  chats: { 'C1-D': [{ id: 1, de: 'agente', texto: 'Hola' }], 'C2-D': [{ id: 2, de: 'agente', texto: 'Hola' }] },
  evidencias: [],
  revision: {},
  entregas: {},
})

describe('parches en vivo', () => {
  it('manda solo lo cambiado y el otro dispositivo queda igual', () => {
    const a = base(),
      b = base()
    const antes = instantanea(a)
    const foto = 'data:image/jpeg;base64,AAAA'
    a.steps[0].avance = 0.8
    a.chats['C1-D'].push({ id: 'x-5', de: 'capataz', texto: 'Terminé', imagenes: [foto] })
    a.evidencias.push({ id: 'x-6', step_id: 'A-S1', imagenes: [foto], estado: 'validada' })
    a.revision['1.1'] = { estado: 'aprobada' }
    const ops = parche(antes, a)
    expect(ops.find((o) => o.k === 'steps').up).toEqual([{ id: 'A-S1', avance: 0.8 }])
    expect(ops.some((o) => o.k === 'chats' && o.sub === 'C2-D')).toBe(false)
    const p = empacar(ops)
    expect(p.imgs).toEqual([foto]) // la foto viaja una sola vez
    aplicarParche(b, desempacar(clonar(p)))
    expect(b).toEqual(a)
  })

  it('no pierde lo que otro dispositivo agregó a la misma lista al mismo tiempo', () => {
    const a = base(),
      b = base()
    const antes = instantanea(a)
    a.chats['C1-D'].push({ id: 'a-1', de: 'agente', texto: 'Oficina técnica pide un documento' })
    b.chats['C1-D'].push({ id: 'b-1', de: 'capataz', texto: 'Terminamos el izaje' })
    aplicarParche(b, parche(antes, a))
    expect(b.chats['C1-D'].map((m) => m.id)).toEqual([1, 'a-1', 'b-1'])
  })

  it('lo que el otro dispositivo sacó de una lista se saca también acá', () => {
    const a = base(),
      b = base()
    const antes = instantanea(a)
    a.steps = a.steps.filter((x) => x.id !== 'A-S2')
    aplicarParche(b, parche(antes, a))
    expect(b.steps.map((x) => x.id)).toEqual(['A-S1'])
  })

  it('sin cambios no hay parche', () => {
    const a = base()
    expect(parche(instantanea(a), a)).toEqual([])
  })
})
