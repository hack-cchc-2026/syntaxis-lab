import { test } from 'node:test'
import assert from 'node:assert/strict'

import { formatoCLP, formatoPct, formatoUF } from './formato.ts'

test('CLP con separador de miles y sin decimales', () => {
  assert.equal(formatoCLP(1234567), '$1.234.567')
  assert.equal(formatoCLP(1234567.6), '$1.234.568')
})

test('UF con dos decimales y coma decimal', () => {
  assert.equal(formatoUF(1234.5), 'UF 1.234,50')
})

test('porcentaje con un decimal', () => {
  assert.equal(formatoPct(0.825), '82,5 %')
})
