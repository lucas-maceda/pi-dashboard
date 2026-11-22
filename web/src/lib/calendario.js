/**
 * Eventos que manda el servidor: { titulo, inicio, fin, todo_el_dia, color }.
 * Con hora: «2026-11-13T14:00+01:00» (hora local). De todo el día: «2026-11-13», con `fin` exclusivo.
 */
const dos = (n) => String(n).padStart(2, '0')

export function fechaLocal(ms) {
  const d = new Date(ms)
  return `${d.getFullYear()}-${dos(d.getMonth() + 1)}-${dos(d.getDate())}`
}

export const horaDe = (iso) => iso.slice(11, 16)

function manana(ahoraMs) {
  const d = new Date(ahoraMs)
  d.setHours(0, 0, 0, 0)
  d.setDate(d.getDate() + 1)
  return d.getTime()
}

const pendiente = (e, hoy, ahoraMs) => (e.todo_el_dia ? e.fin > hoy : Date.parse(e.fin) > ahoraMs)

/** Lo que queda de hoy (lo que ya terminó no sale), en el orden del servidor. */
export function proximosDeHoy(eventos, ahoraMs) {
  const hoy = fechaLocal(ahoraMs)
  const finDeHoy = manana(ahoraMs)
  return eventos.filter((e) => pendiente(e, hoy, ahoraMs)
    && (e.todo_el_dia ? e.inicio <= hoy : Date.parse(e.inicio) < finDeHoy))
}

/** [{ fecha, eventos }] desde hoy; lo que empezó antes y sigue cuenta para hoy. */
export function porDias(eventos, ahoraMs) {
  const hoy = fechaLocal(ahoraMs)
  const grupos = new Map()
  for (const e of eventos) {
    if (!pendiente(e, hoy, ahoraMs)) continue
    const dia = e.inicio.slice(0, 10) < hoy ? hoy : e.inicio.slice(0, 10)
    if (!grupos.has(dia)) grupos.set(dia, [])
    grupos.get(dia).push(e)
  }
  return [...grupos].sort(([a], [b]) => a.localeCompare(b)).map(([fecha, evs]) => ({ fecha, eventos: evs }))
}

export function nombreDia(fecha, ahoraMs) {
  if (fecha === fechaLocal(ahoraMs)) return 'Hoy'
  if (fecha === fechaLocal(manana(ahoraMs))) return 'Mañana'
  return new Date(fecha + 'T12:00').toLocaleDateString('es-ES', { weekday: 'long', day: 'numeric' })
}

/** En la configuración, ninguno elegido significa «el principal». */
export const calendarioMarcado = (elegidos, cal) => (elegidos.length ? elegidos.includes(cal.id) : cal.principal)

export function alternarCalendario(elegidos, lista, id) {
  const base = elegidos.length ? elegidos : lista.filter((c) => c.principal).map((c) => c.id)
  return base.includes(id) ? base.filter((x) => x !== id) : [...base, id]
}
