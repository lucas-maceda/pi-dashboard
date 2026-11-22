<script>
  import { WIDGETS } from '../lib/widgets.js'
  import { enviar } from '../lib/conexion.svelte.js'
  let { pantallaId, alCerrar } = $props()
  function anadir(tipo) {
    enviar({ accion: 'anadir_widget', pantalla: pantallaId, tipo })
    alCerrar()
  }
</script>

<div class="panel">
  <h2>Añadir widget</h2>
  {#each Object.entries(WIDGETS) as [tipo, def] (tipo)}
    <button class="pildora" onclick={() => anadir(tipo)}>{def.nombre}</button>
  {/each}
  <button class="pildora" onclick={alCerrar}>Cancelar</button>
</div>
