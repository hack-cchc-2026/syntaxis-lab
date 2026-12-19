// Roles, módulos y acciones del sistema (docs/SRS.md, secciones 2.2 y 7).
// La fuente de verdad de los permisos es el backend; esto sirve para tipar y mostrar.

export const ROLES = [
  'admin',
  'gerencia',
  'oficina_tecnica',
  'planificacion',
  'capataz',
  'mandante',
  'lectura',
] as const
export type Rol = (typeof ROLES)[number]

export const MODULOS = [
  'usuarios',
  'mantenedores',
  'bmp',
  'programa',
  'reportes',
  'revision_edp',
  'edp',
  'war_room',
] as const
export type Modulo = (typeof MODULOS)[number]

export const ACCIONES = ['ver', 'crear', 'editar', 'aprobar', 'eliminar'] as const
export type Accion = (typeof ACCIONES)[number]

export const NOMBRE_MODULO: Record<Modulo, string> = {
  usuarios: 'Usuarios y roles',
  mantenedores: 'Mantenedores',
  bmp: 'Bases de medición y pago',
  programa: 'Programa y Gantt',
  reportes: 'Reportes de terreno',
  revision_edp: 'Revisión del EDP',
  edp: 'Estados de pago enviados',
  war_room: 'War room',
}

export const NOMBRE_ACCION: Record<Accion, string> = {
  ver: 'ver',
  crear: 'crear',
  editar: 'editar',
  aprobar: 'aprobar',
  eliminar: 'eliminar',
}

export const NOMBRE_ROL: Record<Rol, string> = {
  admin: 'Administración',
  gerencia: 'Gerencia',
  oficina_tecnica: 'Oficina técnica',
  planificacion: 'Planificación',
  capataz: 'Capataz',
  mandante: 'Mandante',
  lectura: 'Lectura',
}
