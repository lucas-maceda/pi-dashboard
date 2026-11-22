<script>
  import { onMount } from 'svelte'
  import { GridStack } from 'gridstack'
  import { enviar, datoDe } from '../lib/conexion.svelte.js'
  import { WIDGETS } from '../lib/widgets.js'
  import { ultimoGesto } from '../lib/gestos.js'
  import { temaActivo } from '../lib/temaActivo.svelte.js'
  import { temaPorId, componenteDe } from '../temas/index.js'

  let { pantalla, editando, alTocar, oculto = null } = $props()
  const ficha = $derived(temaPorId(temaActivo.id))
  const COLUMNAS = 6
  const FILAS = 4
  const ALTO_PUNTOS = 28
  const ALTO_BARRA = 60 // barra de ajustes: en modo edición la rejilla baja para no quedar tapada
  let contenedor
  const ctx = { grid: null }
  let sincronizando = false

  const altoCelda = () => Math.floor((window.innerHeight - ALTO_PUNTOS - (editando ? ALTO_BARRA : 0)) / FILAS)

  onMount(() => {
    ctx.grid = GridStack.init({
      column: COLUMNAS, maxRow: FILAS, cellHeight: altoCelda(), margin: 6,
      float: true, staticGrid: !editando, animate: true,
    }, contenedor)
    // Solo se mandan los widgets que han cambiado; el servidor valida el conjunto.
    ctx.grid.on('change', (_e, items) => {
      if (sincronizando || !items?.length) return
      const posiciones = items.map((n) => ({ id: n.id, x: n.x, y: n.y, w: n.w, h: n.h }))
      enviar({ accion: 'colocar_widgets', pantalla: pantalla.id, posiciones })
    })
    ctx.grid.on('dragstop resizestop', () => { ultimoGesto.t = performance.now() })
    const alRedimensionar = () => ctx.grid.cellHeight(altoCelda())
    window.addEventListener('resize', alRedimensionar)
    return () => {
      window.removeEventListener('resize', alRedimensionar)
      ctx.grid.destroy(false)
      ctx.grid = null
    }
  })

  $effect(() => {
    const estatica = !editando // se lee antes de la guarda para que el efecto dependa de ello
    if (!ctx.grid) return
    ctx.grid.setStatic(estatica)
    ctx.grid.cellHeight(altoCelda())
  })

  // Posiciones que manda el servidor: se aplican todas de una vez (load sin añadir ni quitar),
  // así gridstack resuelve bien los intercambios y un movimiento rechazado vuelve a su sitio.
  $effect(() => {
    const posiciones = pantalla.widgets.map((w) => ({ id: w.id, x: w.x, y: w.y, w: w.w, h: w.h }))
    if (!ctx.grid) return
    sincronizando = true
    try {
      ctx.grid.load(posiciones, false)
    } finally {
      sincronizando = false
    }
  })

  // Añadir y quitar elementos lo hace Svelte; aquí solo se le avisa a gridstack.
  function item(node) {
    if (ctx.grid) ctx.grid.makeWidget(node)
    return {
      destroy() { if (ctx.grid) ctx.grid.removeWidget(node, false) },
    }
  }

  function pulsar(e, w) {
    if (e.target.closest('button')) return
    if (performance.now() - ultimoGesto.t < 400) return
    alTocar(w.id, e.currentTarget.getBoundingClientRect())
  }
</script>

<div class="grid-stack" class:con-barra={editando} bind:this={contenedor}>
  {#each pantalla.widgets as w (w.id)}
    {@const C = componenteDe(w.tipo, ficha, WIDGETS)}
    <div class="grid-stack-item" gs-id={w.id} gs-x={w.x} gs-y={w.y} gs-w={w.w} gs-h={w.h} use:item>
      <div class="grid-stack-item-content tarjeta" class:editando role="button" tabindex="0"
           style:visibility={w.id === oculto ? 'hidden' : null}
           onclick={(e) => pulsar(e, w)} onkeydown={(e) => e.key === 'Enter' && alTocar(w.id)}>
        {#if C}
          <C widget={w} dato={datoDe(w.id)} completo={false} />
        {:else}
          <p class="secundario">Widget desconocido: {w.tipo}</p>
        {/if}
        {#if editando}
          <button class="quitar" aria-label="Quitar widget"
                  onclick={() => enviar({ accion: 'quitar_widget', widget: w.id })}>✕</button>
        {/if}
      </div>
    </div>
  {/each}
</div>

<style>
  .grid-stack { height: calc(100vh - 28px); }
  .grid-stack.con-barra { margin-top: 60px; height: calc(100vh - 88px); }
  .tarjeta { transition: transform var(--t-pop) ease-out; }
  .tarjeta:not(.editando):active { transform: scale(var(--escala-pop)); }
  .quitar { position: absolute; top: 8px; right: 8px; width: 32px; height: 32px; border-radius: 50%;
    border: 1px solid var(--borde); background: var(--panel); color: var(--texto); z-index: 5; }
</style>
