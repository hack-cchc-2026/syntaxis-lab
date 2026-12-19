import type { Accion, Me, Modulo } from '@syntaxis/shared'

/** El backend decide; esto solo oculta botones que igual responderían 403. */
export function puede(me: Me, modulo: Modulo, accion: Accion): boolean {
  return me.permisos.some((p) => p.modulo === modulo && p.acciones.includes(accion))
}
