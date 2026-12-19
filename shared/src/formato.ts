// Formatos chilenos para montos y porcentajes (RNF-09).

const clp = new Intl.NumberFormat('es-CL', {
  style: 'currency',
  currency: 'CLP',
  maximumFractionDigits: 0,
})
const decimal2 = new Intl.NumberFormat('es-CL', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})
const decimal1 = new Intl.NumberFormat('es-CL', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
})

/** 1234567 -> "$1.234.567" */
export function formatoCLP(monto: number): string {
  return clp.format(monto)
}

/** 1234.5 -> "UF 1.234,50" */
export function formatoUF(monto: number): string {
  return `UF ${decimal2.format(monto)}`
}

/** 0.825 -> "82,5 %" */
export function formatoPct(fraccion: number): string {
  return `${decimal1.format(fraccion * 100)} %`
}
