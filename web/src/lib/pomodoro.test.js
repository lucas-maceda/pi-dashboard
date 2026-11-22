import { describe, it, expect } from 'vitest'
import { segundosRestantes, formatoMMSS } from './pomodoro.js'

describe('pomodoro', () => {
  it('parado: usa el restante del servidor', () => {
    expect(segundosRestantes({ corriendo: false, restante: 1500, fin: null }, 0, 0)).toBe(1500)
  })
  it('corriendo: calcula desde fin con el desfase de reloj', () => {
    const p = { corriendo: true, restante: 0, fin: 2000 }
    expect(segundosRestantes(p, 1000, 400)).toBe(600)
    expect(segundosRestantes(p, 5000, 0)).toBe(0)
  })
  it('sin estado devuelve 0', () => {
    expect(segundosRestantes(null, 0, 0)).toBe(0)
  })
  it('formato mm:ss redondeando hacia arriba', () => {
    expect(formatoMMSS(1500)).toBe('25:00')
    expect(formatoMMSS(59.2)).toBe('01:00')
    expect(formatoMMSS(0)).toBe('00:00')
  })
})
