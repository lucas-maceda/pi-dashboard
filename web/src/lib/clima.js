const CODIGOS = [
  [[0], 'Despejado', 'sol'],
  [[1, 2], 'Poco nuboso', 'sol'],
  [[3], 'Nublado', 'nubes'],
  [[45, 48], 'Niebla', 'niebla'],
  [[51, 53, 55, 56, 57], 'Llovizna', 'lluvia'],
  [[61, 63, 65, 66, 67, 80, 81, 82], 'Lluvia', 'lluvia'],
  [[71, 73, 75, 77, 85, 86], 'Nieve', 'nieve'],
  [[95, 96, 99], 'Tormenta', 'tormenta'],
]

/**
 * Código WMO de Open-Meteo → { texto, tono }. El tono elige el fondo y los colores de la tarjeta;
 * de noche el cielo despejado es 'noche' y el resto lleva su variante oscura (data-noche).
 */
export function describirClima(codigo, esDia = true) {
  for (const [codigos, texto, tono] of CODIGOS) {
    if (codigos.includes(codigo)) {
      return { texto, tono: !esDia && tono === 'sol' ? 'noche' : tono }
    }
  }
  return { texto: '—', tono: 'nubes' }
}
