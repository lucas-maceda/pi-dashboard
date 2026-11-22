<script>
  import { estado, enviar, datoDe } from '../lib/conexion.svelte.js'
  import { solDeHoy } from '../lib/tema.js'
  import { TEMAS } from '../temas/index.js'
  import MiniTema from './MiniTema.svelte'
  import BuscadorCiudad from './BuscadorCiudad.svelte'
  import EstadoFuente from './EstadoFuente.svelte'
  let { alCerrar } = $props()

  const tema = $derived(estado.layout.tema)
  const sol = $derived(datoDe('sol'))
  const hoy = $derived(solDeHoy(sol?.dato, new Date(estado.ahora)))
  // Si no hay ciudad, se propone la del primer widget del tiempo que tenga una.
  const ciudadDelTiempo = $derived(estado.layout.pantallas.flatMap((p) => p.widgets)
    .find((w) => w.tipo === 'tiempo' && w.config.ubicacion)?.config.ubicacion)
  const cambiar = (valores) => enviar({ accion: 'cambiar_tema', valores })
  // Primero los temas pensados para esa franja.
  const ordenados = (franja) => [...TEMAS].sort((a, b) => (b.franja === franja) - (a.franja === franja))

  function alternarAuto(e) {
    const auto = e.currentTarget.checked
    cambiar(auto && !tema.ubicacion && ciudadDelTiempo ? { auto, ubicacion: ciudadDelTiempo } : { auto })
  }
</script>

<div class="panel">
  <h2>Tema</h2>
  <label><input type="checkbox" checked={tema.auto} onchange={alternarAuto} /> Cambiar solo con el sol</label>
  {#if !tema.auto}
    <div class="fila">
      {#each TEMAS as t (t.id)}
        <MiniTema ficha={t} elegido={t.id === tema.actual} alElegir={() => cambiar({ actual: t.id })} />
      {/each}
    </div>
  {:else}
    <h3>De día</h3>
    <div class="fila">
      {#each ordenados('dia') as t (t.id)}
        <MiniTema ficha={t} elegido={t.id === tema.dia} alElegir={() => cambiar({ dia: t.id })} />
      {/each}
    </div>
    <h3>De noche</h3>
    <div class="fila">
      {#each ordenados('noche') as t (t.id)}
        <MiniTema ficha={t} elegido={t.id === tema.noche} alElegir={() => cambiar({ noche: t.id })} />
      {/each}
    </div>
    <p>Ciudad: <strong>{tema.ubicacion?.nombre ?? 'ninguna'}</strong> <EstadoFuente dato={sol} /></p>
    {#if !tema.ubicacion}
      <p class="secundario">Elige una ciudad. Mientras tanto se cambia a las 8:00 y a las 21:00.</p>
    {:else if hoy}
      <p class="secundario">Hoy amanece a las {hoy.amanecer} y anochece a las {hoy.anochecer}.</p>
    {/if}
    <BuscadorCiudad alElegir={(ubicacion) => cambiar({ ubicacion })} />
  {/if}
  <button class="pildora" onclick={alCerrar}>Cerrar</button>
</div>

<style>
  h2, h3 { margin: 0; }
  .fila { display: flex; flex-wrap: wrap; gap: 8px; }
</style>
