/** Llamadas a /api/cuentas con la sesión abierta por el PIN (dura lo que la pestaña). */
const CLAVE = 'dashboard-sesion'

function leerSesion() {
  try { return sessionStorage.getItem(CLAVE) } catch { return null }
}
function guardarSesion(valor) {
  try { valor ? sessionStorage.setItem(CLAVE, valor) : sessionStorage.removeItem(CLAVE) } catch { /* sin almacenamiento: se pide el PIN otra vez */ }
}

export class ErrorApi extends Error {
  constructor(estado, mensaje) { super(mensaje); this.estado = estado }
}

export async function api(metodo, ruta, cuerpo) {
  let r
  try {
    r = await fetch(`/api/cuentas${ruta}`, {
      method: metodo,
      headers: { 'Content-Type': 'application/json', 'X-Sesion': leerSesion() ?? '' },
      body: cuerpo ? JSON.stringify(cuerpo) : undefined,
    })
  } catch {
    throw new ErrorApi(0, 'No se pudo hablar con el servidor')
  }
  const datos = await r.json().catch(() => ({}))
  if (r.status === 401) guardarSesion(null)
  if (!r.ok) {
    const generico = r.status === 422 ? 'Datos no válidos' : `Error del servidor (${r.status})`
    throw new ErrorApi(r.status, typeof datos.detail === 'string' ? datos.detail : generico)
  }
  if (datos.sesion) guardarSesion(datos.sesion)
  return datos
}

/** El kiosko de la Pi abre la web con ?kiosko: ahí no se enseña «Cuentas». */
export const esKiosko = () => new URLSearchParams(location.search).has('kiosko')
