import { describe, it, expect } from 'vitest'
import { textoContador } from './gmail.js'

describe('textoContador', () => {
  it('número o «N+» si hay más', () => {
    expect(textoContador(0, false)).toBe('0')
    expect(textoContador(7, false)).toBe('7')
    expect(textoContador(100, true)).toBe('100+')
  })
})
