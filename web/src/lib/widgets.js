import Reloj from '../widgets/Reloj.svelte'
import Tiempo from '../widgets/Tiempo.svelte'
import Pomodoro from '../widgets/Pomodoro.svelte'
import Gmail from '../widgets/Gmail.svelte'
import Calendario from '../widgets/Calendario.svelte'
import Spotify from '../widgets/Spotify.svelte'
import Tareas from '../widgets/Tareas.svelte'
import UsoIA from '../widgets/UsoIA.svelte'

/** Catálogo de widgets de la web. Las claves coinciden con layout.CATALOGO del servidor. */
export const WIDGETS = {
  reloj: { nombre: 'Reloj', componente: Reloj },
  tiempo: { nombre: 'Tiempo', componente: Tiempo },
  pomodoro: { nombre: 'Pomodoro', componente: Pomodoro },
  gmail: { nombre: 'Gmail', componente: Gmail },
  calendario: { nombre: 'Calendario', componente: Calendario },
  spotify: { nombre: 'Spotify', componente: Spotify },
  tareas: { nombre: 'Tareas', componente: Tareas },
  uso: { nombre: 'Uso de IA', componente: UsoIA },
}
