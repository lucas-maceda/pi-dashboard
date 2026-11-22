import { describe, expect, it } from 'vitest'
import { claseFecha, textoFecha, visibles, afectadas } from './tareas.js'

const ahora = new Date(2026, 10, 13, 12, 0).getTime() // 13-11-2026, hora local

describe('fechas', () => {
  it('clasifica vencida, hoy y futura', () => {
    expect(claseFecha('2026-11-12', ahora)).toBe('vencida')
    expect(claseFecha('2026-11-13', ahora)).toBe('hoy')
    expect(claseFecha('2026-11-14', ahora)).toBe(null)
    expect(claseFecha(null, ahora)).toBe(null)
  })
  it('texto corto', () => {
    expect(textoFecha('2026-11-13', ahora)).toBe('Hoy')
    expect(textoFecha('2026-11-14', ahora)).toBe('Mañana')
    expect(textoFecha('2026-11-12', ahora)).toBe('Ayer')
    expect(textoFecha('2026-11-20', ahora)).toBe('20 nov')
    expect(textoFecha(null, ahora)).toBe('')
  })
})

describe('qué se ve', () => {
  const tareas = [
    { id: 'a', padre: null }, { id: 'h', padre: 'a' }, { id: 'b', padre: null },
  ]
  it('marcar una tarea afecta también a sus subtareas', () => {
    expect(afectadas(tareas, 'a')).toEqual(['a', 'h'])
    expect(afectadas(tareas, 'h')).toEqual(['h'])
  })
  it('las ya enviadas a Google no se ven aunque el servidor aún no se haya enterado', () => {
    expect(visibles(tareas, new Set(['a', 'h'])).map((t) => t.id)).toEqual(['b'])
    expect(visibles(tareas, new Set()).length).toBe(3)
  })
})
