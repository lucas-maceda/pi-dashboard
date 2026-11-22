/**
 * Biblioteca de temas. Cada tema es una carpeta con:
 * - tema.js: ficha { id, nombre, franja: 'dia'|'noche', cifras: 'puntos'|'texto', widgets?: { <tipo>: Componente } }
 *   (importa su tema.css);
 * - tema.css: todo dentro de @scope ([data-tema="<id>"]) to ([data-tema]) { :scope { variables } ...reglas propias }
 *   (el límite "to ([data-tema])" evita que las reglas se cuelen en una miniatura de otro tema).
 * Para añadir un tema: crear su carpeta y añadirlo a TEMAS.
 */
import cristal from './cristal/tema.js'
import fosforo from './fosforo/tema.js'
import bloques from './bloques/tema.js'
import oled from './oled/tema.js'

export const TEMAS = [cristal, fosforo, bloques, oled]
export const POR_DEFECTO = 'cristal'

export function temaPorId(id) {
  return TEMAS.find((t) => t.id === id) ?? TEMAS.find((t) => t.id === POR_DEFECTO)
}

/** Componente que pinta un widget: el propio del tema si lo trae, si no el normal del catálogo. */
export function componenteDe(tipo, ficha, widgets) {
  return ficha?.widgets?.[tipo] ?? widgets[tipo]?.componente
}
