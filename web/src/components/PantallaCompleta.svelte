<script>
  import { WIDGETS } from '../lib/widgets.js'
  import { datoDe } from '../lib/conexion.svelte.js'
  import { deslizable, ultimoGesto } from '../lib/gestos.js'
  import { temaActivo } from '../lib/temaActivo.svelte.js'
  import { temaPorId, componenteDe } from '../temas/index.js'
  import { crecer, aparecer } from '../lib/animaciones.js'
  import { onMount } from 'svelte'
  let { widget, origen = null, alCerrar, alTerminarCierre } = $props()
  // Hora pequeña junto a la ✕ (como la barra de un teléfono); no en el Reloj, que ya la enseña en grande.
  const conHora = $derived(widget.tipo !== 'reloj')
  const dos = (n) => String(n).padStart(2, '0')
  let ahora = $state(new Date())
  onMount(() => {
    const t = setInterval(() => (ahora = new Date()), 1000)
    return () => clearInterval(t)
  })
  const hora = $derived(`${dos(ahora.getHours())}:${dos(ahora.getMinutes())}`)
  const C = $derived(componenteDe(widget.tipo, temaPorId(temaActivo.id), WIDGETS))
  // Tocar en cualquier sitio que no sea un control vuelve a la rejilla (igual que se abrió).
  function pulsar(e) {
    if (e.target.closest('button, a, input, select, textarea, label')) return
    if (performance.now() - ultimoGesto.t < 400) return // venía de deslizar
    alCerrar()
  }
</script>

<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions (el teclado cierra con el botón ✕) -->
<div class="completa" class:con-hora={conHora} onclick={pulsar} use:deslizable={{ activo: true, alDeslizar: (d) => d === 'abajo' && alCerrar() }}
     transition:crecer|global={{ origen }} onoutroend={alTerminarCierre}>
  <div class="cuerpo" in:aparecer|global={{ umbral: 0.4 }} out:aparecer|global={{ umbral: 0.5 }}>
    {#if C}
      <C {widget} dato={datoDe(widget.id)} completo={true} />
    {/if}
  </div>
  {#if conHora}<span class="hora">{hora}</span>{/if}
  <button class="cerrar" onclick={alCerrar} aria-label="Cerrar">✕</button>
</div>

<style>
  .completa { position: fixed; inset: 0; z-index: 10; background: var(--fondo-completa); display: flex; flex-direction: column;
    container: modulo / size; --hueco-cerrar: 56px; }
  .completa.con-hora { --hueco-cerrar: 130px; }
  .hora { position: absolute; top: 14px; right: 70px; height: 44px; display: flex; align-items: center;
    font-size: 20px; font-weight: 600; font-variant-numeric: tabular-nums; color: var(--texto); pointer-events: none; }
  .cuerpo { flex: 1; display: flex; flex-direction: column; min-height: 0; }
  .cerrar { position: absolute; top: 14px; right: 14px; width: 44px; height: 44px; border-radius: 50%;
    border: 1px solid var(--borde); background: var(--relleno-suave); color: var(--texto); font-size: 18px; }
</style>
