<script>
  // Número en matriz de puntos. El SVG conserva la proporción y llena el hueco que le dejen.
  import { puntosDe, FILAS } from '../lib/matriz.js'
  let { texto } = $props()
  const m = $derived(puntosDe(texto))
</script>

<svg class="matriz" viewBox="-0.5 -0.5 {m.ancho + 1} {FILAS + 1}" preserveAspectRatio="xMidYMid meet"
     style:aspect-ratio="{m.ancho + 1} / {FILAS + 1}" role="img" aria-label={texto}>
  {#each m.puntos as p}
    <circle cx={p.x + 0.5} cy={p.y + 0.5} r={p.on ? 0.3 : 0.12} class:on={p.on} />
  {/each}
</svg>

<style>
  .matriz { display: block; height: 100%; max-width: 100%; min-width: 0; min-height: 0; }
  circle { fill: currentColor; opacity: var(--matriz-apagado); }
  circle.on { opacity: 1; }
</style>
