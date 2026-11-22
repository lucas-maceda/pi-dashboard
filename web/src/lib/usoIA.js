/** Ventana vigente: si ya pasó el reinicio (o no hay), cuenta como 0 % sin hora. */
export function vigente(v, ahoraMs) {
  if (!v) return { usado: 0, reinicio: null, reiniciada: false }
  if (v.reinicio * 1000 <= ahoraMs) return { usado: 0, reinicio: null, reiniciada: true }
  return { usado: v.usado, reinicio: v.reinicio, reiniciada: false }
}

const unir = (a, ua, b, ub) => (b ? `${a} ${ua} ${b} ${ub}` : `${a} ${ua}`)

/** Tiempo que falta para el reinicio: «3 d 4 h», «2 h 13 min», «45 min». */
export function faltan(reinicioS, ahoraMs) {
  const min = Math.floor((reinicioS * 1000 - ahoraMs) / 60000)
  if (min < 1) return 'menos de 1 min'
  if (min >= 1440) return unir(Math.floor(min / 1440), 'd', Math.floor((min % 1440) / 60), 'h')
  if (min >= 60) return unir(Math.floor(min / 60), 'h', min % 60, 'min')
  return `${min} min`
}

const dos = (n) => String(n).padStart(2, '0')

/** Hora local del reinicio: «18:00» si es hoy, «lun 09:00» otro día. */
export function horaReinicio(reinicioS, ahoraMs) {
  const d = new Date(reinicioS * 1000)
  const hora = `${dos(d.getHours())}:${dos(d.getMinutes())}`
  if (d.toDateString() === new Date(ahoraMs).toDateString()) return hora
  const dia = d.toLocaleDateString('es-ES', { weekday: 'short' }).replace('.', '')
  return `${dia} ${hora}`
}

export function nivel(usado) {
  if (usado > 80) return 'alto'
  if (usado >= 50) return 'medio'
  return null
}

export function cruzoReinicio(v, antesMs, ahoraMs) {
  if (!v) return false
  const r = v.reinicio * 1000
  return r > antesMs && r <= ahoraMs
}

/** El dato recibido tiene más de una hora (el PC lleva rato sin mandar nada). */
export function viejo(recibidoIso, ahoraMs) {
  if (!recibidoIso) return false
  return ahoraMs - Date.parse(recibidoIso) > 3600000
}
