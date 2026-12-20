// Lo que el capataz manda desde el teléfono llega a la web al tiro: su mensaje sale antes de que Rito responda,
// mientras Rito piensa viajan sus pasos y, al final, el cambio completo y el aviso de que terminó.
import { afterAll, beforeAll, describe, expect, it } from 'vitest'
import { desempacar, respuestaParcial } from '../src/standalone/vivo.js'

let oido,
  recibidos = []
beforeAll(async () => {
  globalThis.document = {}
  globalThis.window = Object.assign(new EventTarget(), { fetch: async () => new Response('{}') })
  oido = new BroadcastChannel('rito-vivo-obra-demo') // otra pestaña escuchando
  oido.onmessage = (e) => recibidos.push(e.data)
  const m = await import('../src/standalone/api.js')
  await m.install({ server: false })
})
afterAll(() => oido.close())
const esperar = (ms) => new Promise((r) => setTimeout(r, ms))

describe('avances en vivo sin esperar a Rito', () => {
  it('el mensaje del capataz sale antes de la respuesta de Rito', async () => {
    await esperar(50)
    recibidos = []
    const fd = new FormData()
    fd.append('cuadrilla', 'C4')
    fd.append('turno', 'D')
    fd.append('texto', 'terminamos la instalación de luminarias del techo')
    let mensajeAntes = false
    const corriendo = window.__edpStream('/api/evidencia', fd, () => {})
    await esperar(200) // Rito todavía está respondiendo (modo simulado: 500 ms)
    const parches = () => recibidos.filter((m) => m.tipo === 'parche').map((m) => desempacar(m.p))
    const chatDe = (ops) => ops.find((o) => o.k === 'chats' && o.sub === 'C4-D')?.up || []
    mensajeAntes = parches().some((ops) => chatDe(ops).some((x) => x.de === 'capataz' && /luminarias/.test(x.texto)))
    expect(mensajeAntes).toBe(true)
    expect(recibidos.some((m) => m.tipo === 'escribiendo' && m.chat === 'C4-D' && !m.fin)).toBe(true)
    await corriendo
    await esperar(50)
    const ultimo = parches().at(-1)
    expect(chatDe(ultimo).some((x) => x.de === 'agente')).toBe(true)
    expect(recibidos.at(-1)).toMatchObject({ tipo: 'escribiendo', chat: 'C4-D', fin: true })
  })

  it('saca la respuesta de Rito del JSON a medio escribir', () => {
    expect(respuestaParcial('{"resultado":"marcada","respuesta":"Bien ahí, Ana.\\nQuedó')).toBe('Bien ahí, Ana.\nQuedó')
    expect(respuestaParcial('{"resultado":"marcada","respuesta":"Listo \\u00')).toBe('Listo ')
    expect(respuestaParcial('{"resultado":"marcada"')).toBe('')
  })
})
