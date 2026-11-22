import { describe, it, expect } from 'vitest'
import { vigente, faltan, horaReinicio, nivel, cruzoReinicio, viejo } from './usoIA.js'

const ms = (...a) => new Date(2026, 10, 13, ...a).getTime()
const s = (...a) => ms(...a) / 1000

describe('vigente', () => {
  it('sin ventana cuenta como 0 %', () => {
    expect(vigente(null, ms(12))).toEqual({ usado: 0, reinicio: null, reiniciada: false })
  })
  it('ventana futura se conserva', () => {
    expect(vigente({ usado: 23.5, reinicio: s(18) }, ms(12))).toEqual({ usado: 23.5, reinicio: s(18), reiniciada: false })
  })
  it('ventana pasada vuelve a 0 y marca reiniciada', () => {
    expect(vigente({ usado: 90, reinicio: s(10) }, ms(12))).toEqual({ usado: 0, reinicio: null, reiniciada: true })
    expect(vigente({ usado: 90, reinicio: s(12) }, ms(12)).reiniciada).toBe(true)
  })
})

describe('faltan', () => {
  it('formatea según la magnitud', () => {
    expect(faltan(s(14, 13), ms(12))).toBe('2 h 13 min')
    expect(faltan(s(12, 45), ms(12))).toBe('45 min')
    expect(faltan(s(12, 0) + 30, ms(12))).toBe('menos de 1 min')
    expect(faltan(s(12) + 3 * 86400 + 4 * 3600, ms(12))).toBe('3 d 4 h')
  })
  it('omite la parte que vale 0', () => {
    expect(faltan(s(13), ms(12))).toBe('1 h')
    expect(faltan(s(14), ms(12))).toBe('2 h')
    expect(faltan(s(12) + 86400, ms(12))).toBe('1 d')
    expect(faltan(s(12) + 2 * 86400 + 3600, ms(12))).toBe('2 d 1 h')
    expect(faltan(s(12, 59), ms(12))).toBe('59 min')
  })
})

describe('horaReinicio', () => {
  it('mismo día solo la hora', () => {
    expect(horaReinicio(s(18), ms(12))).toBe('18:00')
  })
  it('otro día con día corto', () => {
    // 16 nov 2026 es lunes
    expect(horaReinicio(new Date(2026, 10, 16, 9, 0).getTime() / 1000, ms(12))).toBe('lun 09:00')
  })
})

describe('nivel', () => {
  it('umbrales', () => {
    expect(nivel(49.9)).toBe(null)
    expect(nivel(50)).toBe('medio')
    expect(nivel(80)).toBe('medio')
    expect(nivel(80.1)).toBe('alto')
  })
})

describe('cruzoReinicio', () => {
  it('detecta el cruce en (antes, ahora]', () => {
    const v = { usado: 10, reinicio: s(12) }
    expect(cruzoReinicio(v, ms(11, 59), ms(12))).toBe(true)
    expect(cruzoReinicio(v, ms(12), ms(12, 1))).toBe(false)
    expect(cruzoReinicio(v, ms(11), ms(11, 30))).toBe(false)
    expect(cruzoReinicio(v, ms(12), ms(12))).toBe(false)
    expect(cruzoReinicio(null, ms(11), ms(13))).toBe(false)
  })
})

describe('viejo', () => {
  it('más de una hora', () => {
    const iso = (h, m) => new Date(2026, 10, 13, h, m).toISOString()
    expect(viejo(iso(11, 0), ms(12, 1))).toBe(true)
    expect(viejo(iso(11, 0), ms(12, 0))).toBe(false)
    expect(viejo(undefined, ms(12))).toBe(false)
  })
})
