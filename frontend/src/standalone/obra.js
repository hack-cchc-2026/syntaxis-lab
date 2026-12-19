// Ficha del proyecto, organigrama de terreno, dotación e indicadores de war room. Todo ficticio.

export const FICHA = {
  direccion: 'Ruta B-385 km 14, sector Quebrada Seca, comuna de Sierra Alta (ficticia), Región de Antofagasta',
  coordenadas: '23°41′ S, 69°12′ O (referenciales, ficticias)',
  altitud: '2.850 m s. n. m.',
  regimen: 'Turnos 7x7, día 08:00 a 20:00 y noche 20:00 a 08:00',
  alcance: 'Montaje electromecánico del área de chancado secundario (CWA-100) y del área de molienda y bombeo (CWA-200): estructura metálica, chancador, correa CV-101, bombas de pulpa, piping y bandejas eléctricas.',
  campamento: 'Campamento Los Aromos (ficticio), a 9 km de la faena',
  mutualidad: 'Organismo administrador de la Ley 16.744 (ficticio)',
}

// Organigrama de terreno (personas ficticias). Los capataces salen de las cuadrillas.
export const ORGANIGRAMA = {
  cargo: 'Administrador de contrato', nombre: 'Claudia Riquelme',
  hijos: [
    { cargo: 'Jefe de terreno', nombre: 'Marcelo Fuentes', hijos: 'supervisores' },
    { cargo: 'Jefa de oficina técnica', nombre: 'Daniela Paredes', hijos: [
      { cargo: 'Planificador (P6)', nombre: 'Tomás Gallardo' }, { cargo: 'Control de documentos', nombre: 'Javiera Molina' }, { cargo: 'Costos y EDP', nombre: 'Felipe Araya' }] },
    { cargo: 'Jefe de calidad (QA/QC)', nombre: 'Tomás Saavedra', hijos: [{ cargo: 'Inspectores de calidad', nombre: '3 personas' }] },
    { cargo: 'Jefa de prevención de riesgos', nombre: 'Paula Contreras', hijos: [{ cargo: 'Expertos en prevención', nombre: '3 personas (uno por turno + apoyo)' }] },
  ],
}
export const SUPERVISORES = { C1: 'Héctor Navarro', C2: 'Héctor Navarro', C3: 'Luis Cárdenas', C4: 'Andrea Vidal' }
export const DISCIPLINA = { C1: 'Estructuras', C2: 'Estructuras', C3: 'Mecánica', C4: 'Piping y eléctrico' }
export const INDIRECTOS = [
  ['Administración de contrato', 4], ['Oficina técnica', 6], ['Calidad', 4], ['Prevención de riesgos', 4], ['Supervisión', 5],
  ['Operadores de grúa y rigger', 8], ['Bodega y logística', 5], ['Topografía', 3],
]

// Semanas de la obra (lunes) para las series del war room
export const SEMANAS = ['2026-10-26', '2026-11-02', '2026-11-09', '2026-11-16', '2026-11-23', '2026-11-30', '2026-12-07', '2026-12-14']
const DOT_PLAN = [118, 132, 146, 158, 166, 172, 176, 178]
const DOT_REAL = [104, 117, 128, 139, 147, 151, 155, 158]
const PPC = [0.71, 0.68, 0.74, 0.62, 0.58, 0.55, 0.5, 0.57]
const SPI = [0.95, 0.93, 0.9, 0.87, 0.84, 0.82, 0.79, 0.77]
const CPI = [0.98, 0.97, 0.96, 0.95, 0.94, 0.94, 0.93, 0.93]

export function warRoom({ dotTotal = 158, kpis, edp, presupuesto, steps, plan, propuestas, cumplimiento, proyecto }) {
  const k = dotTotal / DOT_REAL.at(-1), DR = DOT_REAL.map((x) => Math.round(x * k)), DP = DOT_PLAN.map((x) => Math.round(x * k))
  const c = (x, d = 2) => x.toFixed(d).replace('.', ',')
  const ev = presupuesto * kpis.avance_real, pv = presupuesto * kpis.avance_programado
  const cpi = CPI.at(-1), ac = ev / cpi, eac = presupuesto / cpi
  const hh_gastadas = 412000, pf = 0.88, hh_ganadas = hh_gastadas * pf
  const protocolos = steps.filter((s) => s.avance >= 1 && /Protocolo|Reporte|Acta|registro/.test(s.evidencia_exigida) && !s.docs.includes(s.evidencia_exigida)).length
  const restr = plan.trisemanal.semanas.reduce((a, w) => a + w.items.filter((i) => i.restricciones.length).length, 0)
  const hh_total = 468500, ctp = 1, dias_perdidos = 9
  const tile = (grupo, nombre, valor, detalle, estado, ayuda) => ({ grupo, nombre, valor, detalle, estado, ayuda })
  const est = (x, bueno, alerta) => (x >= bueno ? 'bien' : x >= alerta ? 'atencion' : 'critico')
  const estInv = (x, bueno, alerta) => (x <= bueno ? 'bien' : x <= alerta ? 'atencion' : 'critico')
  const docsFaltan = cumplimiento.filter((d) => d.estado === 'falta').length
  const tiles = [
    tile('Plazo', 'Avance físico', `${c(kpis.avance_real * 100, 1)}%`, `programado ${c(kpis.avance_programado * 100, 1)}%`, est(kpis.avance_real / kpis.avance_programado, 0.95, 0.85), 'Ponderado por HH de los steps (avance físico de la BMP)'),
    tile('Plazo', 'SPI', c(kpis.spi), `${kpis.dias_desfase_hoy} días de desfase`, est(kpis.spi, 0.95, 0.85), 'Valor ganado / valor planificado'),
    tile('Plazo', 'Término proyectado', kpis.termino_proyectado.split('-').reverse().join('-'), `${kpis.dias_atraso} días sobre contrato`, estInv(kpis.dias_atraso, 0, 15), 'Earned schedule con el ritmo actual'),
    tile('Plazo', 'PPC semanal', `${Math.round(PPC.at(-1) * 100)}%`, 'meta 80%', est(PPC.at(-1), 0.8, 0.65), 'Tareas comprometidas en el trisemanal que se cumplieron'),
    tile('Costo', 'CPI', c(cpi), `costo real ${(ac / 1e9).toFixed(2).replace('.', ',')} mil MM`, est(cpi, 0.97, 0.9), 'Valor ganado / costo real (costo real sintético)'),
    tile('Costo', 'EAC', `${(eac / 1e9).toFixed(2).replace('.', ',')} mil MM`, `presupuesto ${(presupuesto / 1e9).toFixed(2).replace('.', ',')} mil MM`, est(presupuesto / eac, 0.97, 0.9), 'Estimado al término = presupuesto / CPI'),
    tile('Costo', 'Factor de rendimiento', c(pf), `${Math.round(hh_ganadas / 1000)} mil HH ganadas de ${Math.round(hh_gastadas / 1000)} mil gastadas`, est(pf, 0.95, 0.85), 'HH ganadas / HH gastadas'),
    tile('Recursos', 'Dotación hoy', `${DR.at(-1)}`, `plan ${DP.at(-1)} · ausentismo 4,1%`, est(DR.at(-1) / DP.at(-1), 0.95, 0.85), 'Trabajadores en faena, directos e indirectos'),
    tile('Seguridad', 'Días sin accidentes CTP', '47', `${ctp} accidente con tiempo perdido en la obra`, 'bien', 'CTP: con tiempo perdido'),
    tile('Seguridad', 'Índice de frecuencia', ((ctp * 1e6) / hh_total).toFixed(2).replace('.', ','), `${Math.round(hh_total / 1000)} mil HH trabajadas`, estInv((ctp * 1e6) / hh_total, 2, 4), 'Accidentes CTP × 1.000.000 / HH trabajadas'),
    tile('Seguridad', 'Índice de gravedad', Math.round((dias_perdidos * 1e6) / hh_total).toString(), `${dias_perdidos} días perdidos`, estInv((dias_perdidos * 1e6) / hh_total, 30, 60), 'Días perdidos × 1.000.000 / HH trabajadas'),
    tile('Calidad', 'No conformidades abiertas', '6', '2 con más de 15 días', 'atencion', 'NCR emitidas por QA/QC o el mandante'),
    tile('Calidad', 'Protocolos pendientes', `${protocolos}`, 'tareas terminadas sin su documento', estInv(protocolos, 0, 3), 'Retienen cobro en el EDP'),
    tile('Ingeniería', 'RFI abiertos', '9', '3 vencidos', 'atencion', 'Consultas técnicas al mandante sin respuesta'),
    tile('Ingeniería', 'Restricciones en 3 semanas', `${restr}`, 'material, ingeniería, permisos, predecesoras', estInv(restr, 3, 8), 'Del programa trisemanal'),
    tile('Comercial', 'EDP del mes', `$${(edp.totales.neto / 1e6).toFixed(1).replace('.', ',')} MM`, 'listo el día de corte, 0 HH', 'bien', 'Neto a facturar del EDP N° 3'),
    tile('Comercial', 'Facturado acumulado', `${Math.round(((proyecto.facturado_previo + edp.totales.bruto) / presupuesto) * 100)}%`, 'del monto del contrato', est(((proyecto.facturado_previo + edp.totales.bruto) / presupuesto) / kpis.avance_real, 0.9, 0.75), 'EDP 1 a 3 sobre el monto del contrato'),
    tile('Comercial', 'Órdenes de cambio', `${propuestas.length}`, `${propuestas.filter((p) => p.estado === 'pendiente').length} por aprobar`, propuestas.some((p) => p.estado === 'pendiente') ? 'atencion' : 'bien', 'Tareas fuera del PBC'),
    tile('Comercial', 'Documentos del EDP', docsFaltan ? `${docsFaltan} faltan` : 'Completos', 'F30-1, inspecciones, informes', docsFaltan ? 'critico' : 'bien', 'Cada documento faltante retiene pago'),
  ]
  return {
    tiles,
    series: {
      semanas: SEMANAS,
      dotacion: { plan: DP, real: DR },
      ppc: PPC,
      spi_cpi: { spi: SPI.slice(0, -1).concat([kpis.spi]), cpi: CPI },
    },
    ev, pv, ac, eac, cpi, pf,
  }
}

export function dotacion(cuadrillas) {
  const directos = cuadrillas.flatMap((c) => c.turnos.map((t) => ({ cuadrilla: c.nombre, turno: t.id === 'D' ? 'Día' : 'Noche', personas: t.personas || 0 })))
  const totalDir = directos.reduce((a, x) => a + x.personas, 0)
  const totalInd = INDIRECTOS.reduce((a, x) => a + x[1], 0)
  return { directos, indirectos: INDIRECTOS, total_directos: totalDir, total_indirectos: totalInd, total: totalDir + totalInd }
}
