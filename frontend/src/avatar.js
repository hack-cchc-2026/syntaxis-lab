// Avatares ilustrados para el organigrama: silueta sin rostro con el casco del color de su rol.
// Son dibujos generados aquí (SVG), no fotos de personas.
export const CASCOS = [
  ['jefatura', 'Jefatura', '#f5f5f2', '#2b3140'],
  ['oficina', 'Oficina técnica y calidad', '#2f6fd6', '#23324d'],
  ['prevencion', 'Prevención de riesgos', '#1f9d55', '#23324d'],
  ['supervision', 'Supervisión', '#f47230', '#23324d'],
  ['capataz', 'Capataces y cuadrillas', '#f2c230', '#23324d'],
]
const FONDOS = { jefatura: '#e9edf3', oficina: '#e3edfb', prevencion: '#e2f4ea', supervision: '#fdeadf', capataz: '#fdf5d8' }

export function rolDe(cargo = '') {
  const c = cargo.toLowerCase()
  if (/prevenci/.test(c)) return 'prevencion'
  if (/oficina|planific|document|costos|calidad|inspector/.test(c)) return 'oficina'
  if (/supervisor/.test(c)) return 'supervision'
  if (/capataz|cuadrilla/.test(c)) return 'capataz'
  return 'jefatura'
}

// Variación leve por nombre (ancho de hombros, tono de la silueta) para que no sean todos iguales
const hash = (s) => [...s].reduce((a, ch) => (a * 31 + ch.charCodeAt(0)) >>> 0, 7)
const TONOS = ['#3b4252', '#4a4f5c', '#5b4a42', '#40464f', '#544b47']

function persona(x, y, k, casco, borde, chaleco, tono) {
  // x,y: centro de la cabeza; k: escala
  const s = (v) => +(v * k).toFixed(1)
  return `
  <path d="M${x - s(30)} ${y + s(62)} Q${x - s(30)} ${y + s(22)} ${x} ${y + s(20)} Q${x + s(30)} ${y + s(22)} ${x + s(30)} ${y + s(62)} Z" fill="${chaleco}"/>
  <path d="M${x - s(27)} ${y + s(42)} H${x + s(27)}" stroke="#d7dde4" stroke-width="${s(4)}"/>
  <path d="M${x - s(5)} ${y + s(20)} L${x} ${y + s(62)} L${x + s(5)} ${y + s(20)}" fill="#23324d" opacity=".55"/>
  <circle cx="${x}" cy="${y}" r="${s(15)}" fill="${tono}"/>
  <path d="M${x - s(19)} ${y - s(3)} Q${x - s(18)} ${y - s(24)} ${x} ${y - s(24)} Q${x + s(18)} ${y - s(24)} ${x + s(19)} ${y - s(3)} Z" fill="${casco}" stroke="${borde}" stroke-width="${s(1.2)}"/>
  <rect x="${x - s(23)}" y="${y - s(4)}" width="${s(46)}" height="${s(5)}" rx="${s(2.5)}" fill="${casco}" stroke="${borde}" stroke-width="${s(1.2)}"/>
  <path d="M${x} ${y - s(24)} V${y - s(5)}" stroke="${borde}" stroke-width="${s(1)}" opacity=".35"/>`
}

export function avatar(nombre = '', cargo = '') {
  const rol = rolDe(cargo), [, , casco, borde] = CASCOS.find((c) => c[0] === rol), h = hash(nombre)
  const chaleco = rol === 'jefatura' || rol === 'oficina' ? '#c9d84a' : '#f08a2c'
  const tono = TONOS[h % TONOS.length]
  const grupo = /\d+ personas/.test(nombre)
  const cuerpo = grupo
    ? persona(30, 46, 0.62, casco, borde, chaleco, TONOS[(h + 1) % 5]) + persona(66, 46, 0.62, casco, borde, chaleco, TONOS[(h + 2) % 5]) + persona(48, 40, 0.72, casco, borde, chaleco, tono)
    : persona(48, 42, 0.95 + (h % 3) * 0.03, casco, borde, chaleco, tono)
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96"><defs><clipPath id="c"><circle cx="48" cy="48" r="48"/></clipPath></defs><g clip-path="url(#c)"><rect width="96" height="96" fill="${FONDOS[rol]}"/>${cuerpo}</g></svg>`
  return 'data:image/svg+xml;base64,' + btoa(unescape(encodeURIComponent(svg)))
}
