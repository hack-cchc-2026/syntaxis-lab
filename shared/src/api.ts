// Tipos de las respuestas de la API (a mano hasta generar el cliente desde OpenAPI).

import type { Accion, Modulo, Rol } from './roles.ts'

export interface ProyectoPerfil {
  id: number
  codigo: string
  nombre: string
  roles: Rol[]
}

/** GET /me */
export interface Me {
  persona: { id: number; nombre: string; correo: string }
  proyectos: ProyectoPerfil[]
  proyecto_activo: number | null
  roles: Rol[]
  permisos: { modulo: Modulo; acciones: Accion[] }[]
}

/** Detalle de los 403 de la API. */
export interface ErrorAcceso {
  codigo: 'sin_acceso' | 'sin_permiso'
  mensaje: string
}

export const MENSAJE_SIN_ACCESO =
  'Tu cuenta no tiene acceso. Pide una invitación al administrador del proyecto.'
