<script>
  // Indicador del estilo de la referencia: rayitas (o una línea) con un triángulo amarillo que marca el valor.
  let { valor = 0, tipo = 'rayas', izquierda = '', derecha = '', rayas = 36 } = $props()
  const v = $derived(Math.min(1, Math.max(0, valor || 0)))
</script>

<div class="regla">
  <div class="pista">
  <svg viewBox="0 0 100 12" preserveAspectRatio="none" aria-hidden="true">
    {#if tipo === 'linea'}
      <line x1="0" y1="4" x2="100" y2="4" class="fondo" />
      <line x1="0" y1="4" x2={v * 100} y2="4" class="lleno" />
    {:else}
      {#each Array(rayas) as _, i}
        {@const x = (i / (rayas - 1)) * 100}
        <line x1={x} y1="0" x2={x} y2="8" class:lleno={x <= v * 100} class="raya" />
      {/each}
    {/if}
  </svg>
  <span class="marca" style:left="{v * 100}%"></span>
  </div>
  {#if izquierda || derecha}
    <div class="extremos"><span>{izquierda}</span><span>{derecha}</span></div>
  {/if}
</div>

<style>
  .regla { width: 100%; }
  .pista { position: relative; padding-bottom: clamp(9px, 3.4cqmin, 18px); }
  svg { display: block; width: 100%; height: clamp(8px, 4cqmin, 22px); overflow: visible; }
  line { stroke: currentColor; vector-effect: non-scaling-stroke; }
  .fondo { stroke-opacity: .25; stroke-width: 1.5; }
  .lleno { stroke-width: 1.5; }
  .raya { stroke-opacity: .22; stroke-width: 1.5; }
  .raya.lleno { stroke-opacity: .9; }
  .marca {
    position: absolute; bottom: 0; width: 0; height: 0; transform: translateX(-50%);
    border-left: clamp(4px, 1.6cqmin, 8px) solid transparent; border-right: clamp(4px, 1.6cqmin, 8px) solid transparent;
    border-bottom: clamp(6px, 2.4cqmin, 12px) solid var(--acento);
  }
  .extremos { display: flex; justify-content: space-between; margin-top: 4px; font-size: clamp(10px, 3.8cqmin, 18px); opacity: .7; }
</style>
