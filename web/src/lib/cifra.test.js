import { describe, it, expect } from 'vitest'
import { anchoTexto } from './cifra.js'

describe('anchoTexto', () => {
  it('cuenta números anchos y signos estrechos', () => {
    expect(anchoTexto('11')).toBe(1.24)
    expect(anchoTexto('18:42')).toBe(2.78)
    expect(anchoTexto(7)).toBe(0.62)
  })
  it('nunca da ancho cero', () => {
    expect(anchoTexto('')).toBe(0.62)
  })
})
