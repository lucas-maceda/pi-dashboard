<script>
  // Cifra grande: en matriz de puntos o en texto, según el tema activo (o `modo`, en las miniaturas).
  // El texto va en un SVG igual que la matriz: llena el hueco que le dejen sin salirse, en tarjeta o en pantalla completa.
  import Matriz from './Matriz.svelte'
  import { temaActivo } from '../lib/temaActivo.svelte.js'
  import { temaPorId } from '../temas/index.js'
  import { anchoTexto, ALTO_TEXTO, BASE_TEXTO, ANCHO_MINIMO } from '../lib/cifra.js'
  let { texto, modo = undefined } = $props()
  const forma = $derived(modo ?? temaPorId(temaActivo.id).cifras)
  const real = $derived(anchoTexto(texto))
  // Ancho real medido (font-size 1: unidades del viewBox). Las fuentes de la Pi son más anchas que la estimación.
  let nodo = $state()
  let medido = $state(null)
  const ancho = $derived(Math.max(medido ?? real, ANCHO_MINIMO))
  $effect(() => {
    texto
    if (!nodo) return
    const medir = () => {
      let w = 0
      try { w = nodo.getComputedTextLength() } catch { /* sin medida: se queda la estimación */ }
      medido = w > 0 ? Math.round(w * 100) / 100 : null
    }
    medir()
    document.fonts?.ready?.then(medir)
  })
</script>

{#if forma === 'texto'}
  <svg class="cifra-texto" viewBox="0 {-BASE_TEXTO} {ancho} {ALTO_TEXTO}" preserveAspectRatio="xMidYMid meet"
       style:aspect-ratio="{ancho} / {ALTO_TEXTO}" role="img" aria-label={texto}>
    <text x={ancho / 2} y="0" text-anchor="middle" font-size="1" bind:this={nodo}>{texto}</text>
  </svg>
{:else}
  <Matriz {texto} />
{/if}

<style>
  .cifra-texto { display: block; height: 100%; max-width: 100%; min-width: 0; min-height: 0; overflow: visible; }
  text { fill: currentColor; font-family: var(--fuente-cifras); font-weight: var(--peso-cifras);
    font-variant-numeric: tabular-nums; }
</style>
