// Configuración de cada mantenedor (change add-master-data, tareas 3.1 y 3.2).
// Un solo componente (Mantenedor.tsx) arma tabla, filtros y formulario a partir de esto.

export type Registro = Record<string, unknown> & { id: number; activo?: boolean }

export type Formato = 'texto' | 'codigo' | 'numero' | 'monto' | 'pct' | 'fecha' | 'hora'

export interface Opcion {
  valor: string
  texto: string
}

/** Listas que se usan para elegir en un campo y para mostrar el nombre en la tabla. */
export type NombreFuente =
  | 'empresas'
  | 'contratos'
  | 'turnos'
  | 'cuadrillas'
  | 'cwas'
  | 'cwps'
  | 'partidas'
  | 'personas'

export interface Fuente {
  ruta: (proyectoId: number) => string
  etiqueta: (r: Registro) => string
}

const codigoNombre = (r: Registro) => `${String(r.codigo)} · ${String(r.nombre)}`

export const FUENTES: Record<NombreFuente, Fuente> = {
  empresas: {
    ruta: (p) => `/proyectos/${p}/empresas?incluir_inactivos=true`,
    etiqueta: (r) => String(r.razon_social),
  },
  contratos: {
    ruta: (p) => `/proyectos/${p}/contratos?incluir_inactivos=true`,
    etiqueta: codigoNombre,
  },
  turnos: { ruta: (p) => `/proyectos/${p}/turnos?incluir_inactivos=true`, etiqueta: (r) => String(r.nombre) },
  cuadrillas: {
    ruta: (p) => `/proyectos/${p}/cuadrillas?incluir_inactivos=true`,
    etiqueta: codigoNombre,
  },
  cwas: { ruta: (p) => `/proyectos/${p}/cwas?incluir_inactivos=true`, etiqueta: codigoNombre },
  cwps: { ruta: (p) => `/proyectos/${p}/cwps?incluir_inactivos=true`, etiqueta: codigoNombre },
  partidas: {
    ruta: (p) => `/proyectos/${p}/partidas?incluir_inactivos=true`,
    etiqueta: (r) => `${String(r.codigo)} · ${String(r.descripcion)}`,
  },
  personas: {
    ruta: (p) => `/proyectos/${p}/personas`,
    etiqueta: (r) => String(r.nombre),
  },
}

export interface Columna {
  clave: string
  titulo: string
  formato?: Formato
  fuente?: NombreFuente
  opciones?: Opcion[]
}

export interface CampoForm {
  nombre: string
  etiqueta: string
  tipo: 'texto' | 'numero' | 'fecha' | 'hora' | 'opciones' | 'fuente'
  opciones?: Opcion[]
  fuente?: NombreFuente
  /** Filtra las opciones de la fuente (por ejemplo, solo capataces). */
  filtro?: (r: Registro) => boolean
  obligatorio?: boolean
  ayuda?: string
  defecto?: string
}

export interface ConfigMantenedor {
  id: string
  grupo: 'Contrato' | 'Terreno' | 'AWP' | 'Catálogos'
  titulo: string
  singular: string
  /** Texto del botón y del panel para crear: "Nueva empresa", "Nuevo contrato". */
  nuevo: string
  /** Lista: `/proyectos/{p}/{ruta}` o, con padre, `/{padre.ruta}/{id}/{ruta}`. */
  ruta: string
  /** Registro: `/{rutaItem}/{id}`; en entidades globales cuelga del proyecto. */
  global?: boolean
  padre?: { titulo: string; ruta: string; fuente: NombreFuente }
  descripcion: string
  columnas: Columna[]
  campos: CampoForm[]
  buscarEn: string[]
}

const TIPO_EMPRESA: Opcion[] = [
  { valor: 'mandante', texto: 'Mandante' },
  { valor: 'constructora', texto: 'Constructora' },
  { valor: 'subcontrato', texto: 'Subcontrato' },
]
const TIPO_CONTRATO: Opcion[] = [
  { valor: 'precio_unitario', texto: 'Precio unitario' },
  { valor: 'suma_alzada', texto: 'Suma alzada' },
]
const MONEDA: Opcion[] = [
  { valor: 'CLP', texto: 'Pesos (CLP)' },
  { valor: 'UF', texto: 'UF' },
]
const REAJUSTE: Opcion[] = [
  { valor: 'ninguno', texto: 'Sin reajuste' },
  { valor: 'uf', texto: 'Por UF' },
]
const PERIODICIDAD: Opcion[] = [
  { valor: 'mensual', texto: 'Mensual' },
  { valor: 'quincenal', texto: 'Quincenal' },
]

const codigo = (ayuda?: string): CampoForm => ({
  nombre: 'codigo',
  etiqueta: 'Código',
  tipo: 'texto',
  obligatorio: true,
  ayuda,
})
const nombre: CampoForm = { nombre: 'nombre', etiqueta: 'Nombre', tipo: 'texto', obligatorio: true }

export const MANTENEDORES: ConfigMantenedor[] = [
  {
    id: 'empresas',
    grupo: 'Contrato',
    titulo: 'Empresas',
    singular: 'empresa',
    nuevo: 'Nueva empresa',
    ruta: 'empresas',
    global: true,
    descripcion: 'Mandantes, constructoras y subcontratos. Se comparten entre proyectos.',
    columnas: [
      { clave: 'rut', titulo: 'RUT', formato: 'codigo' },
      { clave: 'razon_social', titulo: 'Razón social' },
      { clave: 'tipo', titulo: 'Tipo', opciones: TIPO_EMPRESA },
    ],
    campos: [
      {
        nombre: 'rut',
        etiqueta: 'RUT',
        tipo: 'texto',
        obligatorio: true,
        ayuda: 'Con o sin puntos, por ejemplo 11.111.111-1',
      },
      { nombre: 'razon_social', etiqueta: 'Razón social', tipo: 'texto', obligatorio: true },
      { nombre: 'tipo', etiqueta: 'Tipo', tipo: 'opciones', opciones: TIPO_EMPRESA, obligatorio: true },
    ],
    buscarEn: ['rut', 'razon_social'],
  },
  {
    id: 'contratos',
    grupo: 'Contrato',
    titulo: 'Contratos',
    singular: 'contrato',
    nuevo: 'Nuevo contrato',
    ruta: 'contratos',
    descripcion: 'Reglas de pago de cada contrato con el mandante.',
    columnas: [
      { clave: 'codigo', titulo: 'Código', formato: 'codigo' },
      { clave: 'nombre', titulo: 'Nombre' },
      { clave: 'tipo', titulo: 'Tipo', opciones: TIPO_CONTRATO },
      { clave: 'mandante_id', titulo: 'Mandante', fuente: 'empresas' },
      { clave: 'retencion_pct', titulo: 'Retención', formato: 'pct' },
      { clave: 'anticipo_pct', titulo: 'Anticipo', formato: 'pct' },
      { clave: 'dia_corte', titulo: 'Día de corte', formato: 'numero' },
    ],
    campos: [
      codigo(),
      nombre,
      { nombre: 'tipo', etiqueta: 'Tipo', tipo: 'opciones', opciones: TIPO_CONTRATO, obligatorio: true },
      {
        nombre: 'mandante_id',
        etiqueta: 'Mandante',
        tipo: 'fuente',
        fuente: 'empresas',
        filtro: (r) => r.tipo === 'mandante',
      },
      { nombre: 'moneda', etiqueta: 'Moneda', tipo: 'opciones', opciones: MONEDA, defecto: 'CLP' },
      { nombre: 'retencion_pct', etiqueta: 'Retención (%)', tipo: 'numero', defecto: '0' },
      { nombre: 'anticipo_pct', etiqueta: 'Anticipo (%)', tipo: 'numero', defecto: '0' },
      {
        nombre: 'amortizacion_pct',
        etiqueta: 'Amortización del anticipo por EDP (%)',
        tipo: 'numero',
        defecto: '0',
      },
      { nombre: 'reajuste', etiqueta: 'Reajuste', tipo: 'opciones', opciones: REAJUSTE, defecto: 'ninguno' },
      {
        nombre: 'periodicidad',
        etiqueta: 'Periodicidad del EDP',
        tipo: 'opciones',
        opciones: PERIODICIDAD,
        defecto: 'mensual',
      },
      { nombre: 'dia_corte', etiqueta: 'Día de corte', tipo: 'numero', defecto: '25' },
    ],
    buscarEn: ['codigo', 'nombre'],
  },
  {
    id: 'partidas',
    grupo: 'Contrato',
    titulo: 'Partidas',
    singular: 'partida',
    nuevo: 'Nueva partida',
    ruta: 'partidas',
    padre: { titulo: 'Contrato', ruta: 'contratos', fuente: 'contratos' },
    descripcion: 'Itemizado del contrato. El total lo calcula el sistema.',
    columnas: [
      { clave: 'codigo', titulo: 'Código', formato: 'codigo' },
      { clave: 'descripcion', titulo: 'Descripción' },
      { clave: 'unidad', titulo: 'Unidad' },
      { clave: 'cantidad', titulo: 'Cantidad', formato: 'numero' },
      { clave: 'precio_unitario', titulo: 'Precio unitario', formato: 'monto' },
      { clave: 'total', titulo: 'Total', formato: 'monto' },
    ],
    campos: [
      codigo('Por ejemplo E-01'),
      { nombre: 'descripcion', etiqueta: 'Descripción', tipo: 'texto', obligatorio: true },
      { nombre: 'unidad', etiqueta: 'Unidad', tipo: 'texto', obligatorio: true, ayuda: 't, m, m2, un, gl' },
      { nombre: 'cantidad', etiqueta: 'Cantidad de contrato', tipo: 'numero', obligatorio: true },
      { nombre: 'precio_unitario', etiqueta: 'Precio unitario', tipo: 'numero', obligatorio: true },
    ],
    buscarEn: ['codigo', 'descripcion'],
  },
  {
    id: 'turnos',
    grupo: 'Terreno',
    titulo: 'Turnos',
    singular: 'turno',
    nuevo: 'Nuevo turno',
    ruta: 'turnos',
    descripcion: 'Horario de cada turno. El turno noche puede cruzar la medianoche.',
    columnas: [
      { clave: 'codigo', titulo: 'Código', formato: 'codigo' },
      { clave: 'nombre', titulo: 'Nombre' },
      { clave: 'inicio', titulo: 'Inicio', formato: 'hora' },
      { clave: 'fin', titulo: 'Término', formato: 'hora' },
    ],
    campos: [
      codigo('Por ejemplo D o N'),
      nombre,
      { nombre: 'inicio', etiqueta: 'Inicio', tipo: 'hora', obligatorio: true, defecto: '08:00' },
      { nombre: 'fin', etiqueta: 'Término', tipo: 'hora', obligatorio: true, defecto: '20:00' },
    ],
    buscarEn: ['codigo', 'nombre'],
  },
  {
    id: 'cuadrillas',
    grupo: 'Terreno',
    titulo: 'Cuadrillas',
    singular: 'cuadrilla',
    nuevo: 'Nueva cuadrilla',
    ruta: 'cuadrillas',
    descripcion: 'Cuadrillas de terreno. El capataz y la dotación se asignan por turno.',
    columnas: [
      { clave: 'codigo', titulo: 'Código', formato: 'codigo' },
      { clave: 'nombre', titulo: 'Nombre' },
      { clave: 'especialidad', titulo: 'Especialidad' },
    ],
    campos: [
      codigo('Por ejemplo C1'),
      nombre,
      { nombre: 'especialidad', etiqueta: 'Especialidad', tipo: 'texto', obligatorio: true },
    ],
    buscarEn: ['codigo', 'nombre', 'especialidad'],
  },
  {
    id: 'asignaciones',
    grupo: 'Terreno',
    titulo: 'Capataz por turno',
    singular: 'asignación',
    nuevo: 'Nueva asignación',
    ruta: 'asignaciones',
    padre: { titulo: 'Cuadrilla', ruta: 'cuadrillas', fuente: 'cuadrillas' },
    descripcion:
      'Quién manda la cuadrilla en cada turno. Sus reportes quedan asociados a esa cuadrilla y turno.',
    columnas: [
      { clave: 'turno_id', titulo: 'Turno', fuente: 'turnos' },
      { clave: 'capataz_id', titulo: 'Capataz', fuente: 'personas' },
      { clave: 'dotacion', titulo: 'Dotación', formato: 'numero' },
    ],
    campos: [
      { nombre: 'turno_id', etiqueta: 'Turno', tipo: 'fuente', fuente: 'turnos', obligatorio: true },
      {
        nombre: 'capataz_id',
        etiqueta: 'Capataz',
        tipo: 'fuente',
        fuente: 'personas',
        filtro: (r) => Array.isArray(r.roles) && r.roles.includes('capataz'),
      },
      { nombre: 'dotacion', etiqueta: 'Dotación (personas)', tipo: 'numero', defecto: '0' },
    ],
    buscarEn: [],
  },
  {
    id: 'cwas',
    grupo: 'AWP',
    titulo: 'Áreas (CWA)',
    singular: 'área',
    nuevo: 'Nueva área',
    ruta: 'cwas',
    descripcion: 'Áreas de construcción del proyecto.',
    columnas: [
      { clave: 'codigo', titulo: 'Código', formato: 'codigo' },
      { clave: 'nombre', titulo: 'Nombre' },
    ],
    campos: [codigo('Por ejemplo CWA-100'), nombre],
    buscarEn: ['codigo', 'nombre'],
  },
  {
    id: 'cwps',
    grupo: 'AWP',
    titulo: 'Paquetes (CWP)',
    singular: 'paquete',
    nuevo: 'Nuevo paquete',
    ruta: 'cwps',
    descripcion: 'Paquetes de construcción dentro de cada área.',
    columnas: [
      { clave: 'codigo', titulo: 'Código', formato: 'codigo' },
      { clave: 'nombre', titulo: 'Nombre' },
      { clave: 'cwa_id', titulo: 'Área', fuente: 'cwas' },
    ],
    campos: [
      codigo('Por ejemplo CWP-110'),
      nombre,
      { nombre: 'cwa_id', etiqueta: 'Área (CWA)', tipo: 'fuente', fuente: 'cwas', obligatorio: true },
    ],
    buscarEn: ['codigo', 'nombre'],
  },
  {
    id: 'iwps',
    grupo: 'AWP',
    titulo: 'Paquetes de trabajo (IWP)',
    singular: 'paquete de trabajo',
    nuevo: 'Nuevo paquete de trabajo',
    ruta: 'iwps',
    descripcion: 'Lo que ejecuta una cuadrilla; se liga a la partida que se paga.',
    columnas: [
      { clave: 'codigo', titulo: 'Código', formato: 'codigo' },
      { clave: 'nombre', titulo: 'Nombre' },
      { clave: 'cwp_id', titulo: 'Paquete', fuente: 'cwps' },
      { clave: 'partida_id', titulo: 'Partida', fuente: 'partidas' },
      { clave: 'cuadrilla_id', titulo: 'Cuadrilla', fuente: 'cuadrillas' },
      { clave: 'cantidad', titulo: 'Cantidad', formato: 'numero' },
    ],
    campos: [
      codigo('Por ejemplo IWP-111'),
      nombre,
      { nombre: 'cwp_id', etiqueta: 'Paquete (CWP)', tipo: 'fuente', fuente: 'cwps', obligatorio: true },
      { nombre: 'partida_id', etiqueta: 'Partida', tipo: 'fuente', fuente: 'partidas' },
      { nombre: 'cuadrilla_id', etiqueta: 'Cuadrilla', tipo: 'fuente', fuente: 'cuadrillas' },
      { nombre: 'cantidad', etiqueta: 'Cantidad', tipo: 'numero' },
    ],
    buscarEn: ['codigo', 'nombre'],
  },
  {
    id: 'causas',
    grupo: 'Catálogos',
    titulo: 'Causas de no avance',
    singular: 'causa',
    nuevo: 'Nueva causa',
    ruta: 'causas-no-avance',
    descripcion: 'Lo que el capataz elige cuando no pudo avanzar.',
    columnas: [
      { clave: 'codigo', titulo: 'Código', formato: 'codigo' },
      { clave: 'nombre', titulo: 'Nombre' },
    ],
    campos: [codigo(), nombre],
    buscarEn: ['codigo', 'nombre'],
  },
  {
    id: 'dias',
    grupo: 'Catálogos',
    titulo: 'Días no laborables',
    singular: 'día no laborable',
    nuevo: 'Nuevo día no laborable',
    ruta: 'dias-no-laborables',
    descripcion: 'Feriados y paralizaciones que el programa no cuenta como días de trabajo.',
    columnas: [
      { clave: 'fecha', titulo: 'Fecha', formato: 'fecha' },
      { clave: 'motivo', titulo: 'Motivo' },
    ],
    campos: [
      { nombre: 'fecha', etiqueta: 'Fecha', tipo: 'fecha', obligatorio: true },
      { nombre: 'motivo', etiqueta: 'Motivo', tipo: 'texto', obligatorio: true },
    ],
    buscarEn: ['motivo'],
  },
]
