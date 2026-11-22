/** Tareas de Google Tasks: { id, titulo, notas, vence ('AAAA-MM-DD' o null), padre }, ya ordenadas. */
import { fechaLocal } from './calendario.js'

const diaMas = (ahoraMs, n) => {
  const d = new Date(ahoraMs)
  d.setDate(d.getDate() + n)
  return fechaLocal(d.getTime())
}

/** 'vencida', 'hoy' o null (sin fecha o más adelante). */
export function claseFecha(vence, ahoraMs) {
  if (!vence) return null
  const hoy = fechaLocal(ahoraMs)
  return vence < hoy ? 'vencida' : vence === hoy ? 'hoy' : null
}

export function textoFecha(vence, ahoraMs) {
  if (!vence) return ''
  if (vence === fechaLocal(ahoraMs)) return 'Hoy'
  if (vence === diaMas(ahoraMs, 1)) return 'Mañana'
  if (vence === diaMas(ahoraMs, -1)) return 'Ayer'
  return new Date(vence + 'T12:00').toLocaleDateString('es-ES', { day: 'numeric', month: 'short' }).replace('.', '')
}

/** La tarea y sus subtareas: al marcar una tarea se tachan (y se completan) todas. */
export const afectadas = (tareas, id) => [id, ...tareas.filter((t) => t.padre === id).map((t) => t.id)]

/** Quita las que ya se mandaron a Google hasta que llegue el dato nuevo sin ellas. */
export const visibles = (tareas, enviadas) => tareas.filter((t) => !enviadas.has(t.id))
