import { cubicOut } from 'svelte/easing'

/** Pasa una duración CSS a ms. Acepta `ms` y `s`: el build minifica `260ms` a `.26s`. Devuelve null si no lo es. */
export function aMs(texto) {
  const m = /^\s*([\d.]+)(ms|s)\s*$/.exec(texto)
  if (!m) return null
  return Math.round(parseFloat(m[1]) * (m[2] === 's' ? 1000 : 1))
}

/** Lee una duración en ms de una variable CSS (p. ej. --t-abre: 260ms). Si no hay DOM o no hay variable, devuelve `porDefecto`. */
export function duracion(variable, porDefecto = 260) {
  if (typeof document === 'undefined') return porDefecto
  return aMs(getComputedStyle(document.documentElement).getPropertyValue(variable)) ?? porDefecto
}

/** Transform de la vista completa en el instante t (0 = encima del recuadro `rect`, 1 = ocupa ancho × alto). */
export function fotogramaCrecer(rect, ancho, alto, t) {
  const x = rect.left * (1 - t)
  const y = rect.top * (1 - t)
  const sx = rect.width / ancho + (1 - rect.width / ancho) * t
  const sy = rect.height / alto + (1 - rect.height / alto) * t
  return `translate(${x}px, ${y}px) scale(${sx}, ${sy})`
}

/** Desplazamiento horizontal: `hacia` es +1 (a la derecha) o −1 (a la izquierda); u va de 0 (en su sitio) a 1 (fuera). */
export function fotogramaDeslizar(hacia, u) {
  return `translateX(${hacia * 100 * u}%)`
}

/** Opacidad que se mantiene a 0 hasta `umbral` y sube lineal hasta 1 en t=1. */
export function aparecerOpacidad(t, umbral) {
  return Math.max(0, (t - umbral) / (1 - umbral))
}

/** Transición Svelte: la pantalla entra o sale de lado. Uso: in:deslizar={{ hacia: dir }} out:deslizar={{ hacia: -dir }} */
export function deslizar(_node, { hacia }) {
  return {
    duration: duracion('--t-desliza'),
    easing: cubicOut,
    css: (_t, u) => `transform: ${fotogramaDeslizar(hacia, u)}`,
  }
}

/**
 * Transición Svelte: crece desde `origen` (un DOMRect en coordenadas de la ventana) hasta la pantalla completa.
 * Sin origen (p. ej. abierto con teclado), solo hace un fundido.
 */
export function crecer(_node, { origen }) {
  const d = duracion('--t-abre')
  if (!origen) return { duration: d, css: (t) => `opacity: ${t}` }
  return {
    duration: d,
    easing: cubicOut,
    css: (t) => `transform-origin: 0 0; transform: ${fotogramaCrecer(origen, innerWidth, innerHeight, t)}; border-radius: ${40 * (1 - t)}px`,
  }
}

/** Transición Svelte para el contenido de la vista completa: invisible hasta `umbral` del recorrido. */
export function aparecer(_node, { umbral }) {
  return { duration: duracion('--t-abre'), css: (t) => `opacity: ${aparecerOpacidad(t, umbral)}` }
}
