import { formatoCLP, formatoUF } from '@syntaxis/shared'

import type { Formato } from '../maestros/config'

const numero = new Intl.NumberFormat('es-CL', { maximumFractionDigits: 3 })
const porcentaje = new Intl.NumberFormat('es-CL', { maximumFractionDigits: 2 })

/** Monto en la moneda del contrato. */
export function formatoMonto(valor: number, moneda = 'CLP'): string {
  return moneda === 'UF' ? formatoUF(valor) : formatoCLP(valor)
}

/** 5 -> "5 %"; 2.5 -> "2,5 %" (los porcentajes de la API van de 0 a 100). */
export function formatoPorcentaje(valor: number): string {
  return `${porcentaje.format(valor)} %`
}

export function formatear(valor: unknown, formato: Formato = 'texto', moneda?: string): string {
  if (valor === null || valor === undefined || valor === '') return '—'
  switch (formato) {
    case 'numero':
      return numero.format(Number(valor))
    case 'monto':
      return formatoMonto(Number(valor), moneda)
    case 'pct':
      return formatoPorcentaje(Number(valor))
    case 'fecha': {
      const [a, m, d] = String(valor).split('-')
      return `${d}-${m}-${a}`
    }
    case 'hora':
      return String(valor).slice(0, 5)
    default:
      return String(valor)
  }
}

/** Para buscar sin importar mayúsculas ni tildes. */
export function normalizar(texto: string): string {
  return texto
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
}
