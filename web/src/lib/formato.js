export function haceCuanto(iso, ahoraMs) {
  if (!iso) return 'sin datos'
  const segundos = (ahoraMs - Date.parse(iso)) / 1000
  if (segundos < 60) return 'ahora'
  if (segundos < 3600) return `hace ${Math.floor(segundos / 60)} min`
  if (segundos < 86400) return `hace ${Math.floor(segundos / 3600)} h`
  return `hace ${Math.floor(segundos / 86400)} d`
}

const dos = (n) => String(n).padStart(2, '0')

/** Hora local si es de hoy («09:05»); si no, día y mes («12 nov»). */
export function horaODia(iso, ahoraMs) {
  const d = new Date(iso)
  if (d.toDateString() === new Date(ahoraMs).toDateString()) return `${dos(d.getHours())}:${dos(d.getMinutes())}`
  return d.toLocaleDateString('es-ES', { day: 'numeric', month: 'short' }).replace('.', '')
}
