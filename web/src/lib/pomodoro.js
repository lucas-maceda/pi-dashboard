export const NOMBRE_FASE = { foco: 'Foco', descanso: 'Descanso', largo: 'Descanso largo' }

/** Segundos que quedan. `desfase` = reloj del servidor - reloj local (segundos). */
export function segundosRestantes(p, ahoraLocal, desfase) {
  if (!p) return 0
  if (!p.corriendo) return p.restante
  return Math.max(0, p.fin - (ahoraLocal + desfase))
}

export function formatoMMSS(segundos) {
  const total = Math.ceil(segundos)
  const m = Math.floor(total / 60)
  return `${String(m).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`
}
