// Capa de planificación: conversa el programa de la obra (Primavera P6) con la BMP del mandante.
//   Actividad P6 nivel 4 (= IWP)  ->  steps nivel 5 (= sub-etapas de la BMP)  ->  EDP
// Todo es sintético. Los formatos (sub-etapas SUM/PRE/CON/ENT, avance físico distinto del de pago,
// PBC, programa trisemanal) siguen la práctica habitual de contratos de construcción y montaje en Chile.

const DAY = 86400000
const toMs = (iso) => Date.parse(iso + 'T00:00:00Z')
const toIso = (ms) => new Date(ms).toISOString().slice(0, 10)
export const addDays = (iso, n) => toIso(toMs(iso) + n * DAY)
const diffDays = (a, b) => Math.round((toMs(a) - toMs(b)) / DAY)

// ---------------------------------------------------------------- BMP estandarizada
// Cada mandante manda su BMP en su formato; aquí queda en una sola tabla:
// RAF | componente | unidad | etapa | sub-etapa | descripción | % avance físico | % avance de pago | evidencia
const GRUPOS = { SUM: 'Suministro', PRE: 'Preparación', CON: 'Construcción', ENT: 'Entrega' }
// [etapa del prototipo, sub-etapa, % físico] (el % de pago ya está en la BMP de cada partida)
const FISICO = {
  'E-01': [['SUM-3', 5], ['PRE-2', 15], ['CON-1', 50], ['CON-2', 15], ['CON-3', 12], ['ENT-1', 3]],
  'E-02': [['CON-1', 90], ['ENT-1', 10]],
  'M-01': null, 'M-02': null, 'M-03': null, 'P-01': null, 'P-02': null, 'EL-01': null, 'EL-02': null,
}
function subEtapa(nombre, i, n) {
  const t = nombre.toLowerCase()
  if (/recepci|suministro/.test(t)) return 'SUM-3'
  if (/prearm|prefabric|replanteo|ordenamiento/.test(t)) return 'PRE-2'
  if (/entrega|punch|carpeta/.test(t)) return 'ENT-1'
  return `CON-${Math.min(Math.max(i, 1), 3)}`
}
// % físico por HH: las etapas de recepción y papeles pesan menos en obra que en el pago
function fisicoDefault(nombre, pago) {
  const t = nombre.toLowerCase()
  if (/recepci|entrega|punch|protocolo|prueba/.test(t)) return Math.max(Math.round(pago * 0.5), 2)
  return null
}

export function bmpEstandar(partidas) {
  const filas = []
  for (const p of partidas) {
    const fis = FISICO[p.codigo]
    let pesos = p.etapas.map((e, i) => (fis ? fis[i]?.[1] : fisicoDefault(e[0], e[1])))
    // reparte lo que falta para que el físico sume 100
    const fijos = pesos.reduce((a, x) => a + (x ?? 0), 0), libres = p.etapas.filter((_, i) => pesos[i] == null)
    const totLib = libres.reduce((a, e) => a + e[1], 0) || 1
    pesos = pesos.map((x, i) => x ?? Math.round(((100 - fijos) * p.etapas[i][1]) / totLib))
    const ajuste = 100 - pesos.reduce((a, x) => a + x, 0); pesos[pesos.indexOf(Math.max(...pesos))] += ajuste
    p.etapas.forEach(([etapa, pago, evid], i) => {
      const sub = fis ? fis[i][0] : subEtapa(etapa, i, p.etapas.length)
      filas.push({ raf: p.codigo, componente: p.descripcion, unidad: p.unidad, grupo: GRUPOS[sub.slice(0, 3)], sub, etapa, fisico: pesos[i], pago, evidencia: evid, criterio_medicion: p.medicion })
    })
  }
  return filas
}

// ---------------------------------------------------------------- Programa (PBC) en formato P6
export const PBC = { revision: 'B', aprobado: '2026-10-02', software: 'Primavera P6 Professional', nivel: 'Nivel 4: una actividad por IWP', trisemanal: 'Semanal, nivel 4, próximas 3 semanas' }

// Actividades P6 del programa vigente, construidas desde los IWP del sistema
export function actividadesDesdePlan(iwps, cwps, steps, iwpExtra = {}) {
  return Object.values(iwps).map((i) => {
    const ss = steps.filter((s) => s.iwp === i.id)
    const ini = ss.reduce((a, s) => (s.inicio < a ? s.inicio : a), '9999'), fin = ss.reduce((a, s) => (s.fin > a ? s.fin : a), '0000')
    const cwp = cwps.find((c) => c.id === i.cwp)
    return { codigo: actCode(i), iwp: i.id, nombre: i.nombre, cwa: cwp?.cwa, cwp: i.cwp, raf: i.partida, cantidad: i.cantidad, cuadrilla: i.cuadrilla, inicio: ini, fin, steps: ss.length,
      origen: iwpExtra[i.id]?.origen || 'PBC rev. B', fuera_pbc: !!iwpExtra[i.id]?.fuera_pbc }
  })
}
const actCode = (i) => `PCS-${i.cwp.replace('CWP-', '')}-${i.id.replace('IWP-', '')}`

// Reparte las sub-etapas de la BMP en la duración de la actividad P6
export function stepsDesdeActividad(act, partida, criterios, bmpFilas) {
  const n = partida.etapas.length, total = Math.max(diffDays(act.fin, act.inicio) + 1, n)
  return partida.etapas.map(([etapa, pct, evid], k) => {
    const fila = bmpFilas.find((f) => f.raf === partida.codigo && f.etapa === etapa)
    return {
      id: `${act.iwp}-S${k + 1}`, iwp: act.iwp, partida: partida.codigo, etapa, nombre: `${etapa}, ${act.nombre}`,
      credito_pct: pct, cantidad: partida.pago !== 'hito' ? (act.cantidad * pct) / 100 : 0, evidencia_exigida: evid,
      criterio: criterios[etapa] || `${etapa} terminada según plano y BMP`, cuadrilla: act.cuadrilla,
      inicio: addDays(act.inicio, Math.round((total * k) / n)), fin: addDays(act.inicio, Math.round((total * (k + 1)) / n) - 1),
      peso_hh: fila?.fisico || Math.max(pct, 5), sub: fila?.sub, avance: 0, historial: [], docs: [],
    }
  })
}

// ---------------------------------------------------------------- XER (formato de intercambio de Primavera P6)
const FECHA_XER = (iso, h = '08:00') => `${iso} ${h}`
export function xerExport(acts, proyecto, cwas, cwps, titulo = 'Programa') {
  const L = []
  const T = (name, fields, rows) => { L.push(`%T\t${name}`, `%F\t${fields.join('\t')}`); for (const r of rows) L.push(`%R\t${r.join('\t')}`) }
  L.push(`ERMHDR\t8.2\t2026-12-19\tProject\tdemo\tdemo\tdbxDatabaseNoName\tProject Management\tCLP`)
  T('PROJECT', ['proj_id', 'proj_short_name', 'plan_start_date', 'plan_end_date'], [[1, proyecto.codigo, FECHA_XER(proyecto.inicio), FECHA_XER(proyecto.termino_contractual, '18:00')]])
  const wbs = [[100, 1, '', proyecto.codigo, `${proyecto.nombre} (${titulo})`]]
  const wid = {}
  cwas.forEach((a, i) => { wid[a.id] = 200 + i; wbs.push([wid[a.id], 1, 100, a.id, a.nombre]) })
  cwps.forEach((c, i) => { wid[c.id] = 300 + i; wbs.push([wid[c.id], 1, wid[c.cwa] ?? 100, c.id, c.nombre]) })
  T('PROJWBS', ['wbs_id', 'proj_id', 'parent_wbs_id', 'wbs_short_name', 'wbs_name'], wbs)
  T('TASK', ['task_id', 'proj_id', 'wbs_id', 'task_code', 'task_name', 'status_code', 'target_start_date', 'target_end_date', 'target_drtn_hr_cnt'],
    acts.map((a, k) => [1000 + k, 1, wid[a.cwp] ?? 100, a.codigo, a.nombre, a.estado_p6 || 'TK_NotStart', FECHA_XER(a.inicio), FECHA_XER(a.fin, '18:00'), (diffDays(a.fin, a.inicio) + 1) * 10]))
  T('UDFTYPE', ['udf_type_id', 'table_name', 'udf_type_label', 'logical_data_type'], [[1, 'TASK', 'RAF', 'FT_TEXT'], [2, 'TASK', 'Cantidad', 'FT_FLOAT_2_DECIMALS'], [3, 'TASK', 'Cuadrilla', 'FT_TEXT']])
  const udf = []
  acts.forEach((a, k) => { if (a.raf) udf.push([1, 1000 + k, a.raf, '']); udf.push([2, 1000 + k, '', a.cantidad ?? '']); if (a.cuadrilla) udf.push([3, 1000 + k, a.cuadrilla, '']) })
  T('UDFVALUE', ['udf_type_id', 'fk_id', 'udf_text', 'udf_number'], udf)
  L.push('%E')
  return L.join('\r\n') + '\r\n'
}

export function xerParse(text) {
  const tablas = {}
  let cur = null, campos = []
  for (const raw of text.split(/\r?\n/)) {
    const c = raw.split('\t')
    if (c[0] === '%T') { cur = c[1]; tablas[cur] = []; campos = [] }
    else if (c[0] === '%F') campos = c.slice(1)
    else if (c[0] === '%R' && cur) tablas[cur].push(Object.fromEntries(campos.map((f, i) => [f, c[i + 1] ?? ''])))
  }
  if (!tablas.TASK) throw new Error('El archivo no parece un .xer de Primavera P6 (no trae la tabla TASK).')
  const wbs = Object.fromEntries((tablas.PROJWBS || []).map((w) => [w.wbs_id, w]))
  const ruta = (id) => { const out = []; let w = wbs[id]; while (w) { out.unshift(w.wbs_short_name); w = wbs[w.parent_wbs_id] } return out }
  const tipos = Object.fromEntries((tablas.UDFTYPE || []).map((u) => [u.udf_type_id, u.udf_type_label]))
  const udf = {}
  for (const v of tablas.UDFVALUE || []) { (udf[v.fk_id] ||= {})[tipos[v.udf_type_id]] = v.udf_text || v.udf_number }
  const d = (x) => (x || '').slice(0, 10)
  return tablas.TASK.map((t) => {
    const r = ruta(t.wbs_id), u = udf[t.task_id] || {}
    const raf = u.RAF || (t.task_name.match(/\[([A-Z]{1,2}-\d{2})\]/) || [])[1] || ''
    return { codigo: t.task_code, nombre: t.task_name.replace(/\s*\[[A-Z]{1,2}-\d{2}\]/, ''), cwa: r.find((x) => x.startsWith('CWA')) || '', cwp: r.find((x) => x.startsWith('CWP')) || '',
      inicio: d(t.target_start_date || t.early_start_date), fin: d(t.target_end_date || t.early_end_date), raf, cantidad: Number(u.Cantidad) || 0, cuadrilla: u.Cuadrilla || '' }
  }).filter((a) => a.inicio && a.fin)
}

// Actividades que trae la revisión C de ejemplo y que todavía no están en el sistema
export const NUEVAS_REV_C = [
  { codigo: 'PCS-110-115', nombre: 'Escaleras de acceso plataformas chancado', cwp: 'CWP-110', raf: 'E-01', cantidad: 35, cuadrilla: 'C1', inicio: '2027-01-11', fin: '2027-01-29' },
  { codigo: 'PCS-130-132', nombre: 'Bandejas sala eléctrica chancado', cwp: 'CWP-130', raf: 'EL-01', cantidad: 260, cuadrilla: 'C4', inicio: '2027-01-04', fin: '2027-01-22' },
  { codigo: 'PCS-220-226', nombre: 'Soportes de piping agua de proceso', cwp: 'CWP-220', raf: '', cantidad: 0, cuadrilla: 'C4', inicio: '2027-01-06', fin: '2027-01-20' },
]

// ---------------------------------------------------------------- Programa trisemanal (lookahead de 3 semanas)
// Restricciones sintéticas por IWP: lo que impide liberar la tarea aunque esté programada
export const RESTRICCIONES = {
  'IWP-123': { tipo: 'Material', texto: 'Polines del tramo 2 en tránsito; llegan el 30-12', libera: '2026-12-30' },
  'IWP-222': { tipo: 'Ingeniería', texto: 'Falta plano de anclaje BP-05 a BP-08 rev. 1', libera: '2027-01-05' },
  'IWP-214': { tipo: 'Permiso', texto: 'Permiso de trabajo en altura del área 200 por renovar', libera: '2026-12-23' },
}

export function trisemanal(steps, hoy, iwps, lista) {
  // semana que parte el lunes siguiente a hoy
  const dow = new Date(toMs(hoy)).getUTCDay(), lunes = addDays(hoy, ((8 - dow) % 7) || 7)
  const semanas = [0, 1, 2].map((k) => ({ desde: addDays(lunes, 7 * k), hasta: addDays(lunes, 7 * k + 6), items: [] }))
  for (const s of steps) {
    if (s.avance >= 1) continue
    for (const w of semanas) {
      if (s.inicio <= w.hasta && s.fin >= w.desde) {
        const r = RESTRICCIONES[s.iwp]
        const motivos = []
        if (r && r.libera > w.desde) motivos.push(`${r.tipo}: ${r.texto}`)
        const her = steps.filter((x) => x.iwp === s.iwp), k = her.findIndex((x) => x.id === s.id), pred = her[k - 1]
        if (pred && pred.avance < 1 && pred.fin < hoy) motivos.push(`Predecesora atrasada: ${pred.etapa.toLowerCase()} (${Math.round(pred.avance * 100)}%)`)
        if (iwps[s.iwp]?.fuera_pbc && !iwps[s.iwp]?.aprobada_mandante) motivos.push('Fuera del PBC: falta visto bueno del mandante')
        w.items.push({ id: s.id, nombre: s.nombre, etapa: s.etapa, sub: s.sub, cuadrilla: s.cuadrilla, avance: s.avance, inicio: s.inicio, fin: s.fin, restricciones: motivos })
        break
      }
    }
  }
  // PPC de la semana pasada: tareas que debían terminar y terminaron
  // últimas 2 semanas cerradas (la semana en curso todavía no se evalúa)
  const hasta = addDays(lunes, -8), desde = addDays(lunes, -21)
  const debian = steps.filter((s) => s.fin >= desde && s.fin <= hasta)
  const cumplidas = debian.filter((s) => s.avance >= 1)
  return { semanas, ppc: { desde, hasta, programadas: debian.length, cumplidas: cumplidas.length, valor: debian.length ? cumplidas.length / debian.length : 0 } }
}

// ---------------------------------------------------------------- Contrato ficticio (solo las cláusulas que usan los agentes)
export const CONTRATO = {
  titulo: 'Contrato N° 4500-118, montaje electromecánico Planta Concentradora Sur (ficticio)',
  clausulas: [
    ['Modalidad', 'Precios unitarios por partida del itemizado; la partida P-02 a suma alzada contra hito.'],
    ['Programa Base (PBC)', 'El programa de la oferta, corregido y aprobado por escrito, es el PBC. Debe estar aprobado antes del primer EDP. Sus actividades, fechas y recursos no cambian sin autorización escrita del mandante.'],
    ['Programa trisemanal', 'Cada semana, a nivel 4, con las actividades de las 3 semanas siguientes y lo ejecutado en la anterior.'],
    ['Software de programación', 'Primavera P6; el contratista entrega el .xer actualizado con cada EDP.'],
    ['Medición y pago', 'Según la BMP del anexo: cada partida se paga por sub-etapas (suministro, preparación, construcción, entrega), con % de avance físico y % de pago distintos, y con la evidencia indicada.'],
    ['Estado de pago', 'Corte el día 25; retención 5%; devolución de anticipo 10% por EDP; reajuste por UF.'],
    ['Documentos para pagar', 'Sin estos documentos el EDP se retiene: F30 y F30-1 de la constructora y subcontratistas, certificado de siniestralidad, informe de gestión mensual, informe KPI, programa trisemanal y .xer actualizados, registro de charlas e inspecciones de seguridad.'],
    ['Trabajos adicionales', 'Solo con orden escrita del administrador de contrato; se valorizan con los precios del itemizado o como mayor obra.'],
  ],
}
