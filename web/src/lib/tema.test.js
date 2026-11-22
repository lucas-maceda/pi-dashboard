import { describe, it, expect } from 'vitest'
import { franjaDe, temaQueToca } from './tema.js'

const SOL = { dias: [
  { fecha: '2026-11-13', amanecer: '08:01', anochecer: '17:56' },
  { fecha: '2026-11-14', amanecer: '08:02', anochecer: '17:55' },
] }
const a = (dia, h, m) => new Date(2026, 10, dia, h, m) // hora local
const TEMA = { actual: 'cristal', auto: true, dia: 'bloques', noche: 'oled', ubicacion: null }

describe('franjaDe', () => {
  it('usa el amanecer y el anochecer de hoy', () => {
    expect(franjaDe(SOL, a(13, 8, 0))).toBe('noche')
    expect(franjaDe(SOL, a(13, 8, 1))).toBe('dia')
    expect(franjaDe(SOL, a(13, 17, 55))).toBe('dia')
    expect(franjaDe(SOL, a(13, 17, 56))).toBe('noche')
    expect(franjaDe(SOL, a(14, 0, 30))).toBe('noche')
    expect(franjaDe(SOL, a(14, 8, 2))).toBe('dia')
  })
  it('sin datos de hoy usa de 8:00 a 21:00', () => {
    expect(franjaDe(undefined, a(13, 7, 59))).toBe('noche')
    expect(franjaDe(null, a(13, 8, 0))).toBe('dia')
    expect(franjaDe({ dias: [] }, a(13, 20, 59))).toBe('dia')
    expect(franjaDe(SOL, a(20, 21, 0))).toBe('noche') // el 20 no está en los datos
  })
})

describe('temaQueToca', () => {
  it('en manual es el elegido', () => {
    expect(temaQueToca({ ...TEMA, auto: false }, SOL, a(13, 12, 0))).toBe('cristal')
  })
  it('en automático es el de la franja', () => {
    expect(temaQueToca(TEMA, SOL, a(13, 12, 0))).toBe('bloques')
    expect(temaQueToca(TEMA, SOL, a(13, 22, 0))).toBe('oled')
  })
  it('sin tema, cristal', () => {
    expect(temaQueToca(undefined, SOL, a(13, 12, 0))).toBe('cristal')
  })
})
