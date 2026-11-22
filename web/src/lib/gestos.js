/** Momento del último gesto (deslizar o arrastrar) para ignorar el "click" que el navegador dispara después. */
export const ultimoGesto = { t: 0 }

export function detectarDeslizamiento(dx, dy, umbral = 60) {
  if (Math.abs(dx) >= umbral && Math.abs(dx) > Math.abs(dy) * 1.5) return dx < 0 ? 'izquierda' : 'derecha'
  if (Math.abs(dy) >= umbral && Math.abs(dy) > Math.abs(dx) * 1.5) return dy < 0 ? 'arriba' : 'abajo'
  return null
}

/**
 * Anula el siguiente "click" (fase de captura) para que deslizar por encima de un botón no lo pulse.
 * Se retira tras ese clic o a los `ms` milisegundos, lo que ocurra antes.
 */
export function tragarSiguienteClic(destino = window, ms = 400) {
  const tragar = (e) => {
    e.stopPropagation()
    e.preventDefault()
    quitar()
  }
  const quitar = () => {
    destino.removeEventListener('click', tragar, { capture: true })
    clearTimeout(temporizador)
  }
  destino.addEventListener('click', tragar, { capture: true })
  const temporizador = setTimeout(quitar, ms)
}

/** Acción Svelte: use:deslizable={{ activo, alDeslizar(direccion) }} */
export function deslizable(node, params) {
  let p = params
  let inicio = null
  const abajo = (e) => { inicio = p.activo ? { x: e.clientX, y: e.clientY } : null }
  const arriba = (e) => {
    if (!inicio) return
    const dir = detectarDeslizamiento(e.clientX - inicio.x, e.clientY - inicio.y)
    inicio = null
    if (dir) {
      ultimoGesto.t = performance.now()
      tragarSiguienteClic()
      p.alDeslizar?.(dir)
    }
  }
  node.addEventListener('pointerdown', abajo)
  node.addEventListener('pointerup', arriba)
  return {
    update(nuevos) { p = nuevos },
    destroy() {
      node.removeEventListener('pointerdown', abajo)
      node.removeEventListener('pointerup', arriba)
    },
  }
}
