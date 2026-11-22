<script>
  import { enviar } from '../lib/conexion.svelte.js'
  import { esKiosko } from '../lib/cuentas.js'
  let { pantalla, indice, total, alAbrirCatalogo, alAbrirCuentas, alAbrirTema, alIr } = $props()
  let nombre = $state('')
  let confirmando = $state(false)
  // Solo depende de valores simples: otros cambios del layout no deben borrar lo que se está escribiendo.
  const idPantalla = $derived(pantalla.id)
  const nombrePantalla = $derived(pantalla.nombre)
  $effect(() => {
    idPantalla
    nombre = nombrePantalla
    confirmando = false
  })

  function mover(delta) {
    const destino = indice + delta
    if (destino < 0 || destino >= total) return
    enviar({ accion: 'mover_pantalla', pantalla: pantalla.id, posicion: destino })
    alIr(destino)
  }
  function anadirPantalla() {
    enviar({ accion: 'anadir_pantalla' })
    alIr(total)
  }
  function borrar() {
    if (!confirmando) { confirmando = true; return }
    enviar({ accion: 'quitar_pantalla', pantalla: pantalla.id })
    alIr(Math.max(0, indice - 1))
  }
  function renombrar() {
    if (nombre.trim() && nombre !== pantalla.nombre) {
      enviar({ accion: 'renombrar_pantalla', pantalla: pantalla.id, nombre })
    }
  }
</script>

<div class="barra">
  <button class="pildora" onclick={alAbrirCatalogo}>＋ Widget</button>
  <input class="nombre" bind:value={nombre} onchange={renombrar} aria-label="Nombre de la pantalla" />
  <button class="pildora" onclick={() => mover(-1)} disabled={indice === 0} aria-label="Mover a la izquierda">◀</button>
  <button class="pildora" onclick={() => mover(1)} disabled={indice === total - 1} aria-label="Mover a la derecha">▶</button>
  <button class="pildora" onclick={anadirPantalla}>＋ Pantalla</button>
  <button class="pildora" onclick={borrar} disabled={total === 1}>{confirmando ? '¿Seguro?' : 'Borrar pantalla'}</button>
  <button class="pildora" onclick={alAbrirTema}>Tema</button>
  {#if !esKiosko()}
    <button class="pildora" onclick={alAbrirCuentas}>Cuentas</button>
  {/if}
</div>

<style>
  /* max-content: con left 50% el ancho disponible es media pantalla y los botones partían su texto. */
  .barra { position: fixed; top: 8px; left: 50%; transform: translateX(-50%); z-index: 8; display: flex; gap: 6px; width: max-content; white-space: nowrap;
    background: var(--panel); border: 1px solid var(--borde); padding: 6px; border-radius: 999px; box-shadow: 0 4px 16px rgba(0,0,0,.12); }
  .nombre { width: 130px; border: none; border-radius: 999px; padding: 0 12px; }
</style>
