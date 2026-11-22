<script>
  import { haceCuanto } from '../lib/formato.js'
  import { estado } from '../lib/conexion.svelte.js'
  let { dato } = $props()
</script>

{#if dato?.estado === 'error'}
  <span class="desfasado" title={dato.error}>⚠ {haceCuanto(dato.actualizado_en, estado.ahora)}</span>
{/if}
