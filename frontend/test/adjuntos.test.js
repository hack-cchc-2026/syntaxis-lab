// Adjuntos y notas de voz en los chats: qué se le pasa a Rito y qué ve el capataz.
import { beforeAll, describe, expect, it } from 'vitest'
import { describirAdjuntos, leerCsv, prepararAdjuntos, tablaATexto, tipoDe } from '../src/standalone/adjuntos.js'

const archivo = (nombre, type, contenido = 'x') => new File([contenido], nombre, { type })

describe('adjuntos', () => {
  it('reconoce cada tipo de archivo', () => {
    expect(tipoDe(archivo('a.jpg', 'image/jpeg'))).toBe('foto')
    expect(tipoDe(archivo('a.mp4', 'video/mp4'))).toBe('video')
    expect(tipoDe(archivo('protocolo.PDF', ''))).toBe('pdf')
    expect(tipoDe(archivo('avance.xlsx', ''))).toBe('planilla')
    expect(tipoDe(archivo('viejo.xls', ''))).toBe('xls')
    expect(tipoDe(archivo('datos.csv', 'text/csv'))).toBe('texto')
    expect(tipoDe(archivo('nota.m4a', 'audio/mp4'))).toBe('audio')
  })

  it('lee CSV con punto y coma y comillas', () => {
    expect(leerCsv('tarea;avance\n"Montaje; eje B";80%')).toEqual([
      ['tarea', 'avance'],
      ['Montaje; eje B', '80%'],
    ])
  })

  it('corta las planillas largas y lo avisa', () => {
    const filas = Array.from({ length: 200 }, (_, i) => [`fila ${i}`, i])
    const txt = tablaATexto(filas)
    expect(txt.split('\n')).toHaveLength(151)
    expect(txt).toMatch(/50 filas más/)
  })

  it('pasa CSV como texto y PDF como documento, y avisa lo que no puede leer', async () => {
    const p = await prepararAdjuntos(
      [
        archivo('avance.csv', 'text/csv', 'tarea,avance\nPernos,50%'),
        archivo('protocolo.pdf', 'application/pdf', '%PDF-1.4'),
        archivo('viejo.xls', ''),
        archivo('nota.m4a', 'audio/mp4'),
      ],
      { audios: [{ texto: 'terminamos los pernos', segundos: 6, url: '' }] },
    )
    expect(p.documentos).toHaveLength(1)
    expect(p.documentos[0].nombre).toBe('protocolo.pdf')
    expect(p.textos[0].texto).toContain('Pernos | 50%')
    expect(p.avisos.join(' ')).toMatch(/\.xls/)
    expect(p.avisos.join(' ')).toMatch(/micrófono/)
    const d = describirAdjuntos(p)
    expect(d).toContain('PDF: protocolo.pdf')
    expect(d).toContain('"terminamos los pernos"')
    expect(d).toContain('Contenido del archivo avance.csv')
  })
})

describe('planillas del capataz sin montos', () => {
  it('saca las columnas de plata y oculta cifras en pesos', async () => {
    const csv =
      'tarea,avance,precio unitario,total\nPernos eje B,80%,$ 12.500,$ 1.250.000\nGrout,50%,3 UF,9 UF\nNota,pago de 2.000.000 pesos,,'
    const p = await prepararAdjuntos([archivo('avance.csv', 'text/csv', csv)], { sinMontos: true })
    const t = p.textos[0].texto
    expect(t).toContain('Pernos eje B | 80%')
    expect(t).not.toMatch(/precio|total|12\.500|1\.250\.000|UF|2\.000\.000/i)
    expect(t).toContain('[monto oculto]')
  })
})

describe('nota de voz del capataz en modo simulado', () => {
  let llamar
  beforeAll(async () => {
    globalThis.window = Object.assign(new EventTarget(), { fetch: async () => new Response('{}') })
    const m = await import('../src/standalone/api.js')
    await m.install({ server: false })
    llamar = async (ruta, opts) => (await window.fetch(ruta, opts)).json()
  })

  it('usa la transcripción como mensaje y no muestra montos', async () => {
    const fd = new FormData()
    fd.append('cuadrilla', 'C1')
    fd.append('turno', 'D')
    fd.append('texto', '')
    fd.append('audio_texto', 'no avanzamos por la lluvia')
    fd.append('audio_segundos', '7')
    await llamar('/api/evidencia', { method: 'POST', body: fd })
    const s = await llamar('/api/state', { method: 'GET' })
    const chat = s.chats['C1-D']
    const mio = chat.filter((m) => m.de === 'capataz').at(-1)
    expect(mio.audio).toMatchObject({ texto: 'no avanzamos por la lluvia', segundos: 7 })
    const resp = chat.at(-1)
    expect(resp.de).toBe('agente')
    expect(resp.cnc?.causa).toBe('clima')
    expect(JSON.stringify(resp)).not.toMatch(/\$|\bEDP\b|estado de pago|monto/i)
  })
})
