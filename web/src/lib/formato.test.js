import { describe, it, expect } from 'vitest'
import { haceCuanto, horaODia } from './formato.js'

const AHORA = Date.parse('2026-11-13T12:00:00Z')

describe('haceCuanto', () => {
  it('franjas', () => {
    expect(haceCuanto('2026-11-13T11:59:30Z', AHORA)).toBe('ahora')
    expect(haceCuanto('2026-11-13T11:55:00Z', AHORA)).toBe('hace 5 min')
    expect(haceCuanto('2026-11-13T09:00:00Z', AHORA)).toBe('hace 3 h')
    expect(haceCuanto('2026-11-11T12:00:00Z', AHORA)).toBe('hace 2 d')
  })
  it('sin fecha', () => {
    expect(haceCuanto(null, AHORA)).toBe('sin datos')
  })
})

describe('horaODia', () => {
  const ahora = new Date(2026, 10, 13, 18, 0).getTime()
  it('hoy: la hora local', () => {
    expect(horaODia(new Date(2026, 10, 13, 9, 5).toISOString(), ahora)).toBe('09:05')
  })
  it('otro día: día y mes', () => {
    expect(horaODia(new Date(2026, 10, 12, 9, 5).toISOString(), ahora)).toBe('12 nov')
  })
})
