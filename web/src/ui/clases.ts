// Clases de la dirección A reutilizadas por los componentes (tokens de design/tokens.json).

export const foco =
  'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus'

export const botonPrimario = `inline-flex h-11 items-center justify-center gap-2 rounded-md bg-primary px-4 font-medium text-on-primary hover:bg-primary-strong disabled:bg-surface-disabled disabled:text-ink-disabled sm:h-9 ${foco}`

export const botonSecundario = `inline-flex h-11 items-center justify-center gap-2 rounded-md border border-line-strong bg-surface px-3 font-medium text-ink hover:bg-canvas disabled:text-ink-disabled sm:h-9 ${foco}`

export const botonPeligro = `inline-flex h-11 items-center justify-center gap-2 rounded-md border border-danger bg-surface px-3 font-medium text-danger hover:bg-danger-soft sm:h-9 ${foco}`

export const entrada =
  'h-11 w-full rounded-md border border-line-strong bg-surface px-2 text-ink placeholder:text-ink-3 disabled:bg-surface-disabled disabled:text-ink-disabled aria-invalid:border-danger sm:h-9 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-focus'

/** Valor en solo lectura: legible y seleccionable (no usa el gris de deshabilitado). */
export const lectura = `flex min-h-11 w-full items-center rounded-md border border-line bg-canvas px-2 text-ink sm:min-h-9 ${foco}`

export const botonPeligroSolido = `inline-flex h-11 items-center justify-center gap-2 rounded-md bg-danger px-4 font-medium text-on-primary disabled:bg-surface-disabled disabled:text-ink-disabled sm:h-9 ${foco}`
