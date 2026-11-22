import { describe, it, expect } from 'vitest'
import { puntosDe, FILAS } from './matriz.js'

describe('matriz de puntos', () => {
  it('cada cifra mide 5 columnas y se separan por una', () => {
    expect(puntosDe('1').ancho).toBe(5)
    expect(puntosDe('12').ancho).toBe(11)
    expect(puntosDe('12:30').ancho).toBe(5 + 1 + 5 + 1 + 1 + 1 + 5 + 1 + 5)
  })
  it('enciende los puntos del glifo', () => {
    const { puntos } = puntosDe('.')
    expect(puntos.filter((p) => p.on)).toEqual([{ x: 0, y: FILAS - 1, on: true }])
  })
  it('ignora caracteres que no conoce', () => {
    expect(puntosDe('1a').ancho).toBe(5)
  })
  it('tiene el signo + para «99+»', () => {
    expect(puntosDe('9+').ancho).toBe(11)
  })
})
