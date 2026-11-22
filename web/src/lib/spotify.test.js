import { describe, it, expect } from 'vitest'
import { progresoActual, minSeg, volumenNuevo } from './spotify.js'

describe('spotify', () => {
  const s = { sonando: true, progreso_ms: 30000, duracion_ms: 200000 }
  const leido = '2026-11-13T12:00:00Z'
  it('el progreso avanza solo mientras suena y no pasa del final', () => {
    expect(progresoActual(s, leido, Date.parse(leido) + 5000)).toBe(35000)
    expect(progresoActual({ ...s, sonando: false }, leido, Date.parse(leido) + 5000)).toBe(30000)
    expect(progresoActual(s, leido, Date.parse(leido) + 999999)).toBe(200000)
    expect(progresoActual({ activo: false }, leido, 0)).toBe(0)
  })
  it('m:ss', () => {
    expect(minSeg(0)).toBe('0:00')
    expect(minSeg(65400)).toBe('1:05')
  })
  it('volumen entre 0 y 100', () => {
    expect(volumenNuevo(95, 10)).toBe(100)
    expect(volumenNuevo(5, -10)).toBe(0)
    expect(volumenNuevo(null, 10)).toBe(60)
  })
})
