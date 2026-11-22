import { describe, it, expect, vi } from 'vitest'
import { detectarDeslizamiento, tragarSiguienteClic } from './gestos.js'

describe('detectarDeslizamiento', () => {
  it('horizontal', () => {
    expect(detectarDeslizamiento(-80, 10)).toBe('izquierda')
    expect(detectarDeslizamiento(90, -5)).toBe('derecha')
  })
  it('vertical', () => {
    expect(detectarDeslizamiento(5, 100)).toBe('abajo')
    expect(detectarDeslizamiento(0, -70)).toBe('arriba')
  })
  it('corto o diagonal no cuenta', () => {
    expect(detectarDeslizamiento(30, 0)).toBe(null)
    expect(detectarDeslizamiento(80, 70)).toBe(null)
  })
})

describe('tragarSiguienteClic', () => {
  const clic = (destino) => {
    const e = new Event('click', { cancelable: true })
    destino.dispatchEvent(e)
    return e.defaultPrevented
  }
  it('anula solo el primer clic', () => {
    const destino = new EventTarget()
    tragarSiguienteClic(destino)
    expect(clic(destino)).toBe(true)
    expect(clic(destino)).toBe(false)
  })
  it('deja de actuar al poco tiempo', () => {
    vi.useFakeTimers()
    try {
      const destino = new EventTarget()
      tragarSiguienteClic(destino)
      vi.advanceTimersByTime(500)
      expect(clic(destino)).toBe(false)
    } finally {
      vi.useRealTimers()
    }
  })
})
