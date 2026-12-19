// Avances en vivo entre dispositivos. La lógica de la demo corre en cada navegador; para que lo que reporta el
// capataz en la APK aparezca al tiro en la web (y al revés), cada cambio del estado se manda como parche:
// solo lo nuevo o cambiado, por id. Viaja por Supabase Realtime (broadcast, sin tablas) entre dispositivos y por
// BroadcastChannel entre pestañas del mismo navegador.

const conId = (a) => Array.isArray(a) && a.length > 0 && a.every((x) => x && typeof x === 'object' && 'id' in x)
const deArrays = (o) =>
  o &&
  typeof o === 'object' &&
  !Array.isArray(o) &&
  Object.keys(o).length > 0 &&
  Object.values(o).every((x) => Array.isArray(x) && (!x.length || conId(x)))

export const instantanea = (s) => Object.fromEntries(Object.entries(s).map(([k, v]) => [k, JSON.stringify(v)]))

// up: lo nuevo o cambiado; orden: los ids como quedaron; fuera: los que este dispositivo sacó
function difArray(viejo, nuevo) {
  const antes = new Map((Array.isArray(viejo) ? viejo : []).map((x) => [String(x?.id), JSON.stringify(x)]))
  const quedan = new Set(nuevo.map((x) => String(x.id)))
  return {
    up: nuevo.filter((x) => antes.get(String(x.id)) !== JSON.stringify(x)),
    orden: nuevo.map((x) => x.id),
    fuera: [...antes.keys()].filter((id) => !quedan.has(id)),
  }
}

// Diferencias entre una instantánea anterior y el estado actual
export function parche(antes, s) {
  const ops = []
  for (const [k, v] of Object.entries(s)) {
    if (antes[k] === JSON.stringify(v)) continue
    const viejo = antes[k] === undefined ? undefined : JSON.parse(antes[k])
    if (conId(v)) ops.push({ k, ...difArray(viejo, v) })
    else if (deArrays(v)) {
      for (const [sub, arr] of Object.entries(v)) {
        if (JSON.stringify(viejo?.[sub]) !== JSON.stringify(arr)) ops.push({ k, sub, ...difArray(viejo?.[sub], arr) })
      }
    } else ops.push({ k, v })
  }
  return ops
}

export function aplicarParche(s, ops) {
  for (const op of ops) {
    if ('v' in op) {
      s[op.k] = op.v
      continue
    }
    if (op.sub !== undefined && (!s[op.k] || typeof s[op.k] !== 'object' || Array.isArray(s[op.k]))) s[op.k] = {}
    const base = (op.sub !== undefined ? s[op.k][op.sub] : s[op.k]) || []
    const m = new Map((Array.isArray(base) ? base : []).map((x) => [String(x.id), x]))
    for (const x of op.up) m.set(String(x.id), x)
    // Lo que se agregó acá mientras el otro dispositivo cambiaba la misma lista no se pierde: va al final
    const enOrden = new Set(op.orden.map(String)),
      fuera = new Set((op.fuera || []).map(String))
    const propios = (Array.isArray(base) ? base : []).filter(
      (x) => !enOrden.has(String(x.id)) && !fuera.has(String(x.id)),
    )
    const arr = [...op.orden.map((id) => m.get(String(id))).filter(Boolean), ...propios]
    if (op.sub !== undefined) s[op.k][op.sub] = arr
    else s[op.k] = arr
  }
  return s
}

// Las fotos (data URL) se mandan una sola vez aunque aparezcan en el chat y en la evidencia
const MARCA = '\u0000img'
export function empacar(obj) {
  const imgs = [],
    idx = new Map()
  const txt = JSON.stringify(obj, (_, v) => {
    if (typeof v !== 'string' || !v.startsWith('data:image')) return v
    if (!idx.has(v)) idx.set(v, imgs.push(v) - 1)
    return MARCA + idx.get(v)
  })
  return { txt, imgs }
}
export const desempacar = ({ txt, imgs = [] }) =>
  JSON.parse(txt, (_, v) => (typeof v === 'string' && v.startsWith(MARCA) ? imgs[+v.slice(MARCA.length)] || '' : v))
export const pesoDe = (p) => p.txt.length + p.imgs.reduce((a, x) => a + x.length, 0)

// Canales: BroadcastChannel siempre; Supabase si /api/settings entrega la URL y la clave publishable
export function crearCanales({ alRecibir, alCambiarEstado, sala = 'obra-demo' }) {
  const yo = Math.random().toString(36).slice(2, 8)
  const estado = { conectado: false, via: [], yo }
  const salidas = []
  const recibir = (m) => m && m.de !== yo && alRecibir(m)
  if (typeof BroadcastChannel !== 'undefined') {
    const bc = new BroadcastChannel(`rito-vivo-${sala}`)
    bc.onmessage = (e) => recibir(e.data)
    salidas.push((m) => bc.postMessage(m))
    estado.via.push('pestañas')
  }
  const enviar = (m) => {
    const msg = { ...m, de: yo }
    for (const s of salidas) {
      try {
        s(msg)
      } catch {
        /* canal caído: el próximo cambio vuelve a intentar */
      }
    }
  }
  async function supabase({ url, key, sala }) {
    const { createClient } = await import('@supabase/supabase-js')
    const cliente = createClient(url, key, { auth: { persistSession: false, autoRefreshToken: false } })
    const canal = cliente.channel(`rito-${sala}`, { config: { broadcast: { self: false } } })
    canal.on('broadcast', { event: 'rito' }, ({ payload }) => recibir(payload))
    canal.subscribe((st) => {
      const antes = estado.conectado
      estado.conectado = st === 'SUBSCRIBED'
      if (estado.conectado && !estado.via.includes('Supabase')) estado.via.push('Supabase')
      if (estado.conectado !== antes) {
        alCambiarEstado?.(estado)
        if (estado.conectado) enviar({ tipo: 'hola' })
      }
    })
    salidas.push((m) => canal.send({ type: 'broadcast', event: 'rito', payload: m }))
  }
  return { enviar, supabase, estado }
}

// Texto de la respuesta de Rito mientras se escribe. Rito contesta un JSON (tarea, avance, respuesta…); de lo que va
// llegando se saca el campo "respuesta", aunque esté a medias, para mostrarlo letra a letra.
export function respuestaParcial(json) {
  const m = /"respuesta"\s*:\s*"((?:[^"\\]|\\.)*)/.exec(json || '')
  if (!m) return ''
  const crudo = m[1].replace(/\\u[0-9a-fA-F]{0,3}$|\\$/, '') // un escape cortado al final se deja para el próximo trozo
  try {
    return JSON.parse(`"${crudo}"`)
  } catch {
    return crudo.replace(/\\n/g, '\n').replace(/\\"/g, '"')
  }
}
