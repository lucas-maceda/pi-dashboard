/** Qué tema se ve ahora: el elegido o, en automático, el de día o el de noche según el sol. */

const SIN_SOL = { amanecer: '08:00', anochecer: '21:00' }

const minutos = (hhmm) => {
  const [h, m] = String(hhmm).split(':').map(Number)
  return h * 60 + m
}
const dos = (n) => String(n).padStart(2, '0')
const fechaLocal = (d) => `${d.getFullYear()}-${dos(d.getMonth() + 1)}-${dos(d.getDate())}`

/** Amanecer y anochecer de hoy, o null si no hay datos. */
export function solDeHoy(sol, ahora) {
  return sol?.dias?.find((d) => d.fecha === fechaLocal(ahora)) ?? null
}

/** 'dia' entre el amanecer (incluido) y el anochecer (excluido) de hoy; sin datos de hoy, de 8:00 a 21:00. */
export function franjaDe(sol, ahora) {
  const hoy = solDeHoy(sol, ahora) ?? SIN_SOL
  const m = ahora.getHours() * 60 + ahora.getMinutes()
  return m >= minutos(hoy.amanecer) && m < minutos(hoy.anochecer) ? 'dia' : 'noche'
}

/** Id del tema que toca (la web usa Cristal si el id no existe). */
export function temaQueToca(tema, sol, ahora) {
  if (!tema) return 'cristal'
  if (!tema.auto) return tema.actual
  return franjaDe(sol, ahora) === 'dia' ? tema.dia : tema.noche
}
