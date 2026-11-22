/**
 * Tareas marcadas (a la espera de mandarse a Google) y ya enviadas (ocultas hasta que el servidor
 * mande el dato sin ellas). Vive fuera de los componentes: la tarjeta y la pantalla completa
 * comparten estado, y los temporizadores siguen aunque el componente se desmonte.
 */
import { afectadas } from './tareas.js'

export const ESPERA = 5000 // entre marcar y mandar (da tiempo a deshacer)
export const CADUCA = 15000 // si Google no la ha completado tras mandarla, vuelve a verse

/** Un almacén de marcas; `enviar` se inyecta para poder probarlo. */
export function crearMarcas(enviar) {
  const tiendas = new Map()

  function tienda(widgetId, lista) {
    const clave = widgetId + ':' + lista
    if (tiendas.has(clave)) return tiendas.get(clave)

    // Se reasignan (no se mutan) para que Svelte note el cambio.
    let marcadas = $state(new Map()) // id raíz → { timer, ids }
    let enviadas = $state(new Set())
    const caducan = new Map() // id → temporizador de caducidad

    function olvidar(id) {
      clearTimeout(caducan.get(id))
      caducan.delete(id)
      if (enviadas.has(id)) {
        const nuevas = new Set(enviadas)
        nuevas.delete(id)
        enviadas = nuevas
      }
    }

    function mandar(raiz) {
      const m = marcadas.get(raiz)
      if (!m) return
      const nuevas = new Map(marcadas)
      nuevas.delete(raiz)
      marcadas = nuevas
      enviadas = new Set([...enviadas, ...m.ids])
      for (const id of m.ids) {
        clearTimeout(caducan.get(id))
        caducan.set(id, setTimeout(() => olvidar(id), CADUCA))
      }
      enviar({ accion: 'completar_tarea', widget: widgetId, tarea: raiz })
    }

    const obj = {
      /** Ids tachados ahora mismo (marcados y sus subtareas). */
      get tachadas() {
        return new Set([...marcadas.values()].flatMap((m) => m.ids))
      },
      get enviadas() {
        return enviadas
      },
      /** Marca o deshace. Una subtarea con su propia marca la deshace; si no, la del padre marcado. */
      tocar(t, tareas) {
        const raiz = marcadas.has(t.id) ? t.id : t.padre && marcadas.has(t.padre) ? t.padre : t.id
        const nuevas = new Map(marcadas)
        if (nuevas.has(raiz)) {
          clearTimeout(nuevas.get(raiz).timer)
          nuevas.delete(raiz)
        } else {
          nuevas.set(raiz, { timer: setTimeout(() => mandar(raiz), ESPERA), ids: afectadas(tareas, raiz) })
        }
        marcadas = nuevas
      },
      /** Olvida las enviadas que el servidor ya no trae. Solo reasigna si cambia algo. */
      podar(tareas) {
        const ids = new Set(tareas.map((t) => t.id))
        for (const id of [...enviadas]) if (!ids.has(id)) olvidar(id)
      },
    }
    tiendas.set(clave, obj)
    return obj
  }

  return { tienda }
}
