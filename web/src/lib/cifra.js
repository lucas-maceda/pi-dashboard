/** Medidas de las cifras en texto (en unidades de 1 em) para dibujarlas en un SVG que escala como la matriz. */

// Alto de las cifras (mayúsculas y números) y dónde cae la línea base, con un poco de margen.
export const ALTO_TEXTO = 0.82
export const BASE_TEXTO = 0.77
// Ancho mínimo de la caja (dos cifras): un número de un solo carácter no se hace gigante.
export const ANCHO_MINIMO = 1.24

const ESTRECHOS = new Set([':', '.', ',', ' ', "'"])

/** Ancho aproximado del texto: números y letras ~0,62 em; signos estrechos 0,3 em. Solo es la primera estimación: Cifra.svelte mide el texto real y la sustituye. */
export function anchoTexto(texto) {
  const ancho = [...String(texto)].reduce((suma, c) => suma + (ESTRECHOS.has(c) ? 0.3 : 0.62), 0)
  return Math.max(0.62, Math.round(ancho * 100) / 100)
}
