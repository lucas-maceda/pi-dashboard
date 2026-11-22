import { describe, it, expect } from 'vitest'
import { describirClima } from './clima.js'

describe('clima', () => {
  it('traduce códigos WMO', () => {
    expect(describirClima(0)).toEqual({ texto: 'Despejado', tono: 'sol' })
    expect(describirClima(63).tono).toBe('lluvia')
    expect(describirClima(45).tono).toBe('niebla')
    expect(describirClima(95).texto).toBe('Tormenta')
  })
  it('de noche el cielo despejado es noche', () => {
    expect(describirClima(0, false).tono).toBe('noche')
    expect(describirClima(63, false).tono).toBe('lluvia')
  })
  it('código desconocido', () => {
    expect(describirClima(12345)).toEqual({ texto: '—', tono: 'nubes' })
  })
})
