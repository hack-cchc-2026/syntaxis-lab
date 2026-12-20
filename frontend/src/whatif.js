// "¿Qué pasaría si…?": modelo simple y transparente sobre la proyección actual de la obra.
// Todo se recalcula en el navegador. Supuestos a la vista en SUPUESTOS.
const DAY = 864e5
const ms = (iso) => Date.parse(iso + 'T00:00:00Z')
const iso = (t) => new Date(t).toISOString().slice(0, 10)

export const VARIABLES = [
  { id: 'prod', nombre: 'Productividad', unidad: '%', min: -20, max: 20, paso: 1, base: 0, ayuda: 'Cambio en el rendimiento de las cuadrillas (HH ganadas / HH gastadas)' },
  { id: 'dot', nombre: 'Dotación adicional', unidad: 'personas', min: 0, max: 40, paso: 2, base: 0, ayuda: 'Personas directas que se suman desde la próxima semana' },
  { id: 'lluvia', nombre: 'Días de lluvia', unidad: 'días', min: 0, max: 10, paso: 1, base: 2, ayuda: 'Días sin trabajo en altura en el próximo mes (la base supone 2)' },
  { id: 'sumin', nombre: 'Atraso de suministro crítico', unidad: 'días', min: 0, max: 30, paso: 1, base: 0, ayuda: 'Equipos o materiales de mecánica que llegan tarde' },
  { id: 'cobro', nombre: 'Días hasta cobrar el EDP', unidad: 'días', min: 0, max: 60, paso: 5, base: 0, ayuda: 'Desde el corte hasta el pago (con 0 HH de confección, la base es 0 días de demora propia)' },
]
export const SUPUESTOS = {
  costo_persona_dia: 95000,        // costo diario de una persona directa (ficticio)
  eficiencia_dotacion: 0.7,        // la gente nueva rinde 70% (inducción, curva de aprendizaje)
  dias_por_lluvia: 0.8,            // un día de lluvia pierde 0,8 días de ruta crítica
  peso_mecanica_critica: 0.5,      // fracción del atraso de suministro que pega en la ruta crítica
  tope_multas: 0.1,                // multas topadas al 10% del contrato
}
export const PRESETS = [
  ['Base', {}],
  ['Llueve 7 días', { lluvia: 7 }],
  ['Sumamos 20 personas', { dot: 20 }],
  ['Polines llegan 3 semanas tarde', { sumin: 21 }],
  ['Mandante paga a 45 días', { cobro: 45 }],
  ['Plan de recuperación', { dot: 16, prod: 8, cobro: 0 }],
]

export function escenario(base, v) {
  const S = SUPUESTOS
  const x = Object.fromEntries(VARIABLES.map((a) => [a.id, v[a.id] ?? a.base]))
  const restante = 1 - base.avance
  const diasBase = Math.max((ms(base.termino_proyectado) - ms(base.hoy)) / DAY, 1)
  const ritmo = restante / diasBase // avance por día con el ritmo actual
  const factorDot = 1 + (x.dot * S.eficiencia_dotacion) / base.dotacion
  const ritmo2 = ritmo * (1 + x.prod / 100) * factorDot
  const dias = restante / ritmo2 + (x.lluvia - 2) * S.dias_por_lluvia + x.sumin * S.peso_mecanica_critica
  const termino = iso(ms(base.hoy) + Math.round(dias) * DAY)
  const atraso = Math.max(Math.round((ms(termino) - ms(base.termino_contractual)) / DAY), 0)
  const multas = Math.min(atraso * base.multa_diaria, base.contrato * S.tope_multas)
  const gg = atraso * base.gg_diarios
  const extra = x.dot * S.costo_persona_dia * dias
  // costo por terminar: lo que falta, al CPI ajustado por productividad
  const etc = (base.contrato - base.ev) / (base.cpi * (1 + x.prod / 100))
  const eac = base.ac + etc + extra
  const meses = Math.max(dias / 30, 1)
  const financiero = base.edp_neto * base.tasa_mensual * (x.cobro / 30) * meses
  const total = multas + gg + extra + financiero + (eac - extra - base.contrato)
  return { x, termino, atraso, multas, gg, extra, eac, financiero, total, dias: Math.round(dias) }
}

// Sensibilidad (tornado): cuánto cambia el costo total al mover cada variable a sus extremos
export function tornado(base) {
  const b = escenario(base, {})
  return VARIABLES.map((a) => {
    const lo = escenario(base, { [a.id]: a.min }).total - b.total
    const hi = escenario(base, { [a.id]: a.max }).total - b.total
    return { ...a, lo, hi, rango: Math.abs(hi - lo) }
  }).sort((p, q) => q.rango - p.rango)
}
