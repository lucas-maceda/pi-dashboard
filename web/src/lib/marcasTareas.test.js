import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { crearMarcas, CADUCA, ESPERA } from './marcasTareas.svelte.js'

const tareas = [
  { id: 'a', padre: null }, { id: 'h', padre: 'a' }, { id: 'b', padre: null },
]

let enviar, marcas
beforeEach(() => {
  vi.useFakeTimers()
  enviar = vi.fn()
  marcas = crearMarcas(enviar)
})
afterEach(() => vi.useRealTimers())

describe('marcas de tareas', () => {
  it('marcar tacha la tarea y sus subtareas, y a los 5 s se envía una vez', () => {
    const t = marcas.tienda('w1', 'L')
    t.tocar(tareas[0], tareas)
    expect([...t.tachadas].sort()).toEqual(['a', 'h'])
    vi.advanceTimersByTime(ESPERA - 1)
    expect(enviar).not.toHaveBeenCalled()
    vi.advanceTimersByTime(1)
    expect(enviar).toHaveBeenCalledTimes(1)
    expect(enviar).toHaveBeenCalledWith({ accion: 'completar_tarea', widget: 'w1', tarea: 'a' })
    expect([...t.enviadas].sort()).toEqual(['a', 'h'])
    expect(t.tachadas.size).toBe(0)
    vi.advanceTimersByTime(ESPERA * 2)
    expect(enviar).toHaveBeenCalledTimes(1)
  })

  it('deshacer antes de los 5 s no envía nada', () => {
    const t = marcas.tienda('w1', 'L')
    t.tocar(tareas[0], tareas)
    vi.advanceTimersByTime(2000)
    t.tocar(tareas[0], tareas)
    expect(t.tachadas.size).toBe(0)
    vi.advanceTimersByTime(ESPERA * 2)
    expect(enviar).not.toHaveBeenCalled()
  })

  it('tocar una subtarea de un padre marcado deshace el padre; con marca propia, la suya', () => {
    const t = marcas.tienda('w1', 'L')
    t.tocar(tareas[0], tareas)
    t.tocar(tareas[1], tareas)
    expect(t.tachadas.size).toBe(0)
    t.tocar(tareas[1], tareas) // marca solo la subtarea
    expect([...t.tachadas]).toEqual(['h'])
    t.tocar(tareas[1], tareas) // su propia marca
    expect(t.tachadas.size).toBe(0)
  })

  it('lo enviado caduca a los 15 s si el servidor sigue trayéndolo', () => {
    const t = marcas.tienda('w1', 'L')
    t.tocar(tareas[2], tareas)
    vi.advanceTimersByTime(ESPERA)
    expect(t.enviadas.has('b')).toBe(true)
    vi.advanceTimersByTime(CADUCA - 1)
    expect(t.enviadas.has('b')).toBe(true)
    vi.advanceTimersByTime(1)
    expect(t.enviadas.has('b')).toBe(false)
  })

  it('podar olvida lo enviado que el servidor ya no trae', () => {
    const t = marcas.tienda('w1', 'L')
    t.tocar(tareas[2], tareas)
    vi.advanceTimersByTime(ESPERA)
    t.podar(tareas)
    expect(t.enviadas.has('b')).toBe(true)
    t.podar(tareas.filter((x) => x.id !== 'b'))
    expect(t.enviadas.size).toBe(0)
  })

  it('tarjeta y pantalla completa ven el mismo estado', () => {
    marcas.tienda('w1', 'L').tocar(tareas[2], tareas)
    expect([...marcas.tienda('w1', 'L').tachadas]).toEqual(['b'])
  })

  it('otra lista u otro widget no arrastra marcas', () => {
    marcas.tienda('w1', 'L').tocar(tareas[2], tareas)
    expect(marcas.tienda('w1', 'M').tachadas.size).toBe(0)
    expect(marcas.tienda('w2', 'L').tachadas.size).toBe(0)
  })
})
