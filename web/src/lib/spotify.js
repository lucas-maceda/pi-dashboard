/** Progreso en ms: el servidor lo da al leer; mientras suena se le suma lo que ha pasado desde entonces.
 *  `ahoraMs` es `Date.now()`: se asume que los relojes del servidor y del cliente están
 *  sincronizados por NTP. `estado.desfase` no sirve aquí (es el desfase del pomodoro con el reloj
 *  monotónico del servidor, no con la hora de pared). */
export function progresoActual(s, actualizadoEn, ahoraMs) {
  if (!s?.duracion_ms) return 0
  const extra = s.sonando && actualizadoEn ? Math.max(0, ahoraMs - Date.parse(actualizadoEn)) : 0
  return Math.min(s.duracion_ms, (s.progreso_ms ?? 0) + extra)
}

export function minSeg(ms) {
  const s = Math.floor(ms / 1000)
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}

export const volumenNuevo = (v, delta) => Math.max(0, Math.min(100, (v ?? 50) + delta))
