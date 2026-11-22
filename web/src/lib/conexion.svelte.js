/** Conexión WebSocket con el servidor y estado compartido de toda la web. */
export const estado = $state({
  conectado: false,
  layout: null,
  fuentes: {},
  cuentas: { google: [], spotify: [] },
  datos: {},
  pomodoro: null,
  desfase: 0,
  error: null,
  ahora: Date.now(), // reloj compartido (ms) para textos como "hace 5 min"; se refresca cada 30 s
})

let ws = null
let intentos = 0
let temporizadorError = null
let relojCompartido = null

export function conectar() {
  relojCompartido ??= setInterval(() => { estado.ahora = Date.now() }, 30000)
  const protocolo = location.protocol === 'https:' ? 'wss' : 'ws'
  ws = new WebSocket(`${protocolo}://${location.host}/ws`)
  ws.onopen = () => { estado.conectado = true; intentos = 0 }
  ws.onmessage = (ev) => recibir(JSON.parse(ev.data))
  ws.onclose = () => {
    estado.conectado = false
    intentos++
    setTimeout(conectar, Math.min(10000, 500 * 2 ** intentos))
  }
}

function recibir(m) {
  if (m.tipo === 'layout') {
    estado.layout = m.layout
    estado.fuentes = m.fuentes
    if (m.cuentas) estado.cuentas = m.cuentas
  } else if (m.tipo === 'dato') {
    estado.datos[m.fuente] = { estado: m.estado, dato: m.dato, actualizado_en: m.actualizado_en, error: m.error }
  } else if (m.tipo === 'pomodoro') {
    estado.pomodoro = m
    estado.desfase = m.ahora - Date.now() / 1000
  } else if (m.tipo === 'error') {
    estado.error = m.mensaje
    clearTimeout(temporizadorError)
    temporizadorError = setTimeout(() => { estado.error = null }, 4000)
  }
}

export function enviar(mensaje) {
  if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(mensaje))
}

export function datoDe(widgetId) {
  return estado.datos[estado.fuentes[widgetId]]
}
