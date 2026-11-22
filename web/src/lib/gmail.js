/** Lo que se pinta en la matriz: el número, o «100+» si Gmail tiene más páginas. */
export const textoContador = (n, hayMas) => `${n}${hayMas ? '+' : ''}`
