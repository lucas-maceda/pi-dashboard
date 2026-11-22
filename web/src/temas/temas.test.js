import { describe, it, expect } from 'vitest'
import { existsSync, readFileSync } from 'node:fs'
import { TEMAS, POR_DEFECTO, temaPorId, componenteDe } from './index.js'

describe('temas', () => {
  it('cada tema tiene una ficha válida y su CSS con su @scope', () => {
    const ids = new Set()
    for (const t of TEMAS) {
      expect(t.id).toMatch(/^[a-z]+$/)
      expect(ids.has(t.id)).toBe(false)
      ids.add(t.id)
      expect(typeof t.nombre).toBe('string')
      expect(['dia', 'noche']).toContain(t.franja)
      expect(['puntos', 'texto']).toContain(t.cifras)
      const css = new URL(`./${t.id}/tema.css`, import.meta.url)
      expect(existsSync(css)).toBe(true)
      expect(readFileSync(css, 'utf8')).toContain(`@scope ([data-tema="${t.id}"]) to ([data-tema])`)
    }
    expect(ids.has(POR_DEFECTO)).toBe(true)
  })
  it('temaPorId usa el de por defecto si no lo conoce', () => {
    expect(temaPorId('cristal').id).toBe('cristal')
    expect(temaPorId('no-existe').id).toBe(POR_DEFECTO)
    expect(temaPorId(undefined).id).toBe(POR_DEFECTO)
  })
  it('componenteDe prefiere el widget propio del tema', () => {
    const widgets = { reloj: { componente: 'Normal' } }
    expect(componenteDe('reloj', { widgets: { reloj: 'Propio' } }, widgets)).toBe('Propio')
    expect(componenteDe('reloj', {}, widgets)).toBe('Normal')
    expect(componenteDe('reloj', undefined, widgets)).toBe('Normal')
    expect(componenteDe('otro', {}, widgets)).toBeUndefined()
  })
})
