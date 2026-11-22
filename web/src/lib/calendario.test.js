import { describe, it, expect } from 'vitest'
import { fechaLocal, horaDe, proximosDeHoy, porDias, nombreDia, alternarCalendario, calendarioMarcado } from './calendario.js'

const AHORA = new Date(2026, 10, 13, 12, 0).getTime() // 13 nov 2026, 12:00
const ev = (titulo, inicio, fin, todo = false) => ({ titulo, inicio, fin, todo_el_dia: todo, color: '#fff' })
const EVENTOS = [
  ev('Pasado', '2026-11-13T09:00', '2026-11-13T10:00'),
  ev('Festivo', '2026-11-13', '2026-11-14', true),
  ev('Comida', '2026-11-13T14:00', '2026-11-13T15:00'),
  ev('Ahora', '2026-11-13T11:30', '2026-11-13T12:30'),
  ev('Mañana', '2026-11-14T10:00', '2026-11-14T11:00'),
  ev('Viaje', '2026-11-12', '2026-11-15', true),
]

describe('calendario', () => {
  it('fecha y hora locales', () => {
    expect(fechaLocal(AHORA)).toBe('2026-11-13')
    expect(horaDe('2026-11-13T14:00+01:00')).toBe('14:00')
  })
  it('próximos de hoy: lo que no ha terminado, incluidos los de todo el día', () => {
    expect(proximosDeHoy(EVENTOS, AHORA).map((e) => e.titulo)).toEqual(['Festivo', 'Comida', 'Ahora', 'Viaje'])
  })
  it('por días: desde hoy, lo empezado antes cuenta para hoy', () => {
    const dias = porDias(EVENTOS, AHORA)
    expect(dias.map((d) => d.fecha)).toEqual(['2026-11-13', '2026-11-14'])
    expect(dias[0].eventos.map((e) => e.titulo)).toEqual(['Festivo', 'Comida', 'Ahora', 'Viaje'])
  })
  it('nombre del día', () => {
    expect(nombreDia('2026-11-13', AHORA)).toBe('Hoy')
    expect(nombreDia('2026-11-14', AHORA)).toBe('Mañana')
    expect(nombreDia('2026-11-16', AHORA)).toBe('lunes 16')
  })
  it('elegir calendarios: vacío es el principal', () => {
    const lista = [{ id: 'yo', principal: true }, { id: 'fam', principal: false }]
    expect(calendarioMarcado([], lista[0])).toBe(true)
    expect(calendarioMarcado([], lista[1])).toBe(false)
    expect(alternarCalendario([], lista, 'fam')).toEqual(['yo', 'fam'])
    expect(alternarCalendario(['yo', 'fam'], lista, 'yo')).toEqual(['fam'])
  })
})
