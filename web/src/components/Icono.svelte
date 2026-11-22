<script>
  // Iconos de control dibujados en SVG (los caracteres ⏸⏭ salen como emoji en algunos sistemas).
  let { nombre } = $props()
</script>

<svg viewBox="0 0 24 24" aria-hidden="true">
  {#if nombre === 'empezar'}
    <path d="M8 5.5v13l10.5-6.5z" />
  {:else if nombre === 'pausar'}
    <rect x="6.5" y="5.5" width="4" height="13" rx="1" /><rect x="13.5" y="5.5" width="4" height="13" rx="1" />
  {:else if nombre === 'saltar' || nombre === 'siguiente'}
    <path d="M5 5.5v13l9-6.5z" /><rect x="15.5" y="5.5" width="3" height="13" rx="1" />
  {:else if nombre === 'anterior'}
    <path d="M19 5.5v13l-9-6.5z" /><rect x="5.5" y="5.5" width="3" height="13" rx="1" />
  {:else if nombre === 'volumen-menos'}
    <path d="M3.5 9.5h3.5l4.5-4v13l-4.5-4H3.5z" /><rect x="14.5" y="11" width="7" height="2" rx="1" />
  {:else if nombre === 'volumen-mas'}
    <path d="M3.5 9.5h3.5l4.5-4v13l-4.5-4H3.5z" /><rect x="14.5" y="11" width="7" height="2" rx="1" />
    <rect x="17" y="8.5" width="2" height="7" rx="1" />
  {:else if nombre === 'reiniciar'}
    <path d="M12 5a7 7 0 1 1-6.6 4.7" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" />
    <path d="M4 4.5v6h6z" />
  {/if}
</svg>

<style>
  svg { width: 100%; height: 100%; fill: currentColor; display: block; }
</style>
