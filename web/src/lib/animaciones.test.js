import { describe, it, expect } from 'vitest'
import { fotogramaCrecer, fotogramaDeslizar, aparecerOpacidad, aMs } from './animaciones.js'

describe('aMs', () => {
  it('entiende ms y s (el build minifica 260ms a .26s)', () => {
    expect(aMs('260ms')).toBe(260)
    expect(aMs(' .26s')).toBe(260)
    expect(aMs('0s')).toBe(0)
    expect(aMs('0ms')).toBe(0)
  })
  it('devuelve null si no es una duración', () => {
    expect(aMs('')).toBe(null)
    expect(aMs('rápido')).toBe(null)
  })
})

describe('fotogramaCrecer', () => {
  const rect = { left: 100, top: 50, width: 200, height: 120 }
  it('en t=0 coincide con el recuadro del widget', () => {
    expect(fotogramaCrecer(rect, 800, 480, 0)).toBe('translate(100px, 50px) scale(0.25, 0.25)')
  })
  it('en t=1 ocupa toda la pantalla', () => {
    expect(fotogramaCrecer(rect, 800, 480, 1)).toBe('translate(0px, 0px) scale(1, 1)')
  })
  it('a mitad interpola posición y escala', () => {
    expect(fotogramaCrecer(rect, 800, 480, 0.5)).toBe('translate(50px, 25px) scale(0.625, 0.625)')
  })
  it('un recuadro de pantalla completa es la identidad en cualquier t', () => {
    const lleno = { left: 0, top: 0, width: 800, height: 480 }
    expect(fotogramaCrecer(lleno, 800, 480, 0.3)).toBe('translate(0px, 0px) scale(1, 1)')
  })
})

describe('fotogramaDeslizar', () => {
  it('desplaza un porcentaje del ancho según u y el sentido', () => {
    expect(fotogramaDeslizar(1, 1)).toBe('translateX(100%)')
    expect(fotogramaDeslizar(-1, 0.5)).toBe('translateX(-50%)')
    expect(fotogramaDeslizar(1, 0)).toBe('translateX(0%)')
  })
})

describe('aparecerOpacidad', () => {
  it('es 0 hasta el umbral y sube linealmente hasta 1', () => {
    expect(aparecerOpacidad(0.2, 0.4)).toBe(0)
    expect(aparecerOpacidad(0.4, 0.4)).toBe(0)
    expect(aparecerOpacidad(0.7, 0.4)).toBeCloseTo(0.5)
    expect(aparecerOpacidad(1, 0.4)).toBe(1)
  })
})
