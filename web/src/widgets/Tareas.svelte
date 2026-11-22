<script module>
  import { enviar } from '../lib/conexion.svelte.js'
  import { crearMarcas } from '../lib/marcasTareas.svelte.js'
  // Compartido por todas las instancias (tarjeta y pantalla completa) y fuera de su ciclo de vida.
  const marcas = crearMarcas(enviar)
</script>

<script>
  import { estado } from '../lib/conexion.svelte.js'
  import { claseFecha, textoFecha, visibles } from '../lib/tareas.js'
  import EstadoFuente from '../components/EstadoFuente.svelte'
  import Cifra from '../components/Cifra.svelte'
  let { widget, dato, completo } = $props()
  const cuenta = $derived(widget.config.cuenta)
  const lista = $derived(widget.config.lista)
  const d = $derived(dato?.estado === 'sin_conectar' ? null : dato?.dato)

  const m = $derived(marcas.tienda(widget.id, lista))
  const tachadas = $derived(m.tachadas)
  const tareas = $derived(d ? visibles(d.tareas, m.enviadas) : [])
  const pendientes = $derived(tareas.filter((t) => !tachadas.has(t.id) && !t.padre).length)

  // Cuando llega un dato nuevo, se olvidan las enviadas que ya no vienen (solo cambia el estado si hay algo que olvidar).
  $effect(() => {
    if (d) m.podar(d.tareas)
  })
</script>

<div class="widget tareas" class:completo>
  {#if !cuenta || !lista}
    <p class="secundario">Elige una cuenta y una lista en ajustes ⚙</p>
  {:else if dato?.estado === 'sin_conectar'}
    <p class="secundario">{dato.error || 'Conecta la cuenta desde el PC'}</p>
  {:else if !d && dato?.estado === 'error'}
    <p class="secundario">No se pudieron leer las tareas <EstadoFuente {dato} /></p>
  {:else if !d}
    <p class="secundario">Cargando las tareas…</p>
  {:else}
    <div class="titulo">{widget.config.nombreLista || 'Tareas'} <EstadoFuente {dato} /></div>
    <div class="cifra">
      <Cifra texto={String(pendientes)} /><span class="unidad">{pendientes === 1 ? 'pendiente' : 'pendientes'}</span>
    </div>
    <!-- En la tarjeta solo va el número; la lista, a pantalla completa. -->
    {#if completo}
      <div class="filas">
        {#each tareas as t (t.id)}
          <button class="fila" class:sub={t.padre} class:tachada={tachadas.has(t.id)} onclick={() => m.tocar(t, d.tareas)}>
            <span class="casilla" aria-hidden="true"></span>
            <span class="texto">
              <span class="nombre">{t.titulo}</span>
              {#if t.notas}<span class="notas">{t.notas}</span>{/if}
            </span>
            {#if t.vence}
              <span class="fecha" data-clase={claseFecha(t.vence, estado.ahora)}>{textoFecha(t.vence, estado.ahora)}</span>
            {/if}
          </button>
        {:else}
          <p class="secundario">Nada pendiente</p>
        {/each}
      </div>
    {/if}
  {/if}
</div>

<style>
  .tareas.completo .cifra { flex: 0 0 auto; height: clamp(40px, 28cqh, 180px); }
  .filas { flex: 1 1 0; display: flex; flex-direction: column; gap: clamp(2px, 1cqh, 8px); overflow-y: auto; min-height: 0;
    font-size: clamp(12px, 4.2cqmin, 22px); }
  .fila { display: grid; grid-template-columns: auto 1fr auto; align-items: start; gap: .6em; width: 100%;
    background: none; border: 0; padding: .3em 0; color: var(--texto); text-align: left; font: inherit;
    touch-action: manipulation; cursor: pointer; }
  .fila.sub { padding-left: 1.6em; }
  .casilla { width: 1em; height: 1em; margin-top: .1em; border: 1.5px solid var(--secundario); border-radius: 50%; }
  .tachada .casilla { background: var(--acento); border-color: var(--acento); }
  .tachada .nombre { text-decoration: line-through; color: var(--secundario); }
  .texto { display: flex; flex-direction: column; min-width: 0; }
  .nombre { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .notas { color: var(--secundario); font-size: .8em; display: -webkit-box; -webkit-line-clamp: 3;
    -webkit-box-orient: vertical; overflow: hidden; white-space: pre-line; }
  .fecha { color: var(--secundario); font-size: .85em; white-space: nowrap; }
  .fecha[data-clase='hoy'] { color: var(--acento); }
  .fecha[data-clase='vencida'] { color: var(--error); }
</style>
