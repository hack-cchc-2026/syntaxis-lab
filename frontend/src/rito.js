// Rito, el amigo de obra del capataz: una pose para cada momento de la conversación.
import saluda from './assets/rito/saluda.webp'
import piensa from './assets/rito/piensa.webp'
import celebra from './assets/rito/celebra.webp'
import lluvia from './assets/rito/lluvia.webp'
import foto from './assets/rito/foto.webp'
import saludaCara from './assets/rito/saluda-cara.webp'
import piensaCara from './assets/rito/piensa-cara.webp'
import celebraCara from './assets/rito/celebra-cara.webp'
import lluviaCara from './assets/rito/lluvia-cara.webp'
import fotoCara from './assets/rito/foto-cara.webp'
import logo from './assets/rito/logo.webp'

export const RITO_LOGO = logo

export const POSES = {
  saluda: { img: saluda, cara: saludaCara, titulo: '¡Buenas, maestro!', alt: 'Rito saluda con la mano' },
  piensa: { img: piensa, cara: piensaCara, titulo: 'Déjame ver…', alt: 'Rito piensa' },
  celebra: { img: celebra, cara: celebraCara, titulo: '¡Meta cumplida!', alt: 'Rito celebra con los brazos arriba' },
  lluvia: { img: lluvia, cara: lluviaCara, titulo: 'Se viene lluvia', alt: 'Rito con paraguas bajo la lluvia' },
  foto: { img: foto, cara: fotoCara, titulo: '¿Me mandas una foto?', alt: 'Rito muestra un teléfono para pedir una foto' },
}

// Elige la pose según lo que respondió el agente
export function poseDe(m) {
  if (!m) return 'saluda'
  if (m.pose) return m.pose
  if (m.error) return 'piensa'
  if (m.cnc) return m.cnc.causa === 'clima' ? 'lluvia' : 'piensa'
  if (m.card) return m.card.estado === 'validada' ? 'celebra' : 'piensa'
  switch (m.resultado) {
    case 'marcada': return 'celebra'
    case 'insuficiente': return 'foto'
    case 'ambigua': case 'no_planificado': return 'piensa'
    default: return /foto|protocolo|documento/i.test(m.texto || '') && /\?/.test(m.texto || '') ? 'foto' : 'saluda'
  }
}
