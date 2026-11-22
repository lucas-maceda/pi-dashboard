<script>
  import { estado } from '../lib/conexion.svelte.js'
  import { proximosDeHoy, porDias, horaDe, nombreDia } from '../lib/calendario.js'
  import EstadoFuente from '../components/EstadoFuente.svelte'
  import Cifra from '../components/Cifra.svelte'
  let { widget, dato, completo } = $props()
  const cuenta = $derived(widget.config.cuenta)
  const c = $derived(dato?.estado === 'sin_conectar' ? null : dato?.dato)
  const hoy = $derived(c ? proximosDeHoy(c.eventos, estado.ahora) : [])
  const siguiente = $derived(hoy.find((e) => !e.todo_el_dia))
  const empezado = $derived(!!siguiente && Date.parse(siguiente.inicio) <= estado.ahora)
  const dias = $derived(c ? porDias(c.eventos, estado.ahora) : [])
</script>

<div class="widget calendario" class:completo>
  {#if !cuenta}
    <p class="secundario">Elige una cuenta en ajustes ⚙</p>
  {:else if dato?.estado === 'sin_conectar'}
    <p class="secundario">Conecta la cuenta desde el PC</p>
  {:else if !c && dato?.estado === 'error'}
    <p class="secundario">No se pudo leer el calendario <EstadoFuente {dato} /></p>
  {:else if !c}
    <p class="secundario">Cargando el calendario…</p>
  {:else}
    <div class="titulo">Hoy <EstadoFuente {dato} /></div>
    <div class="cifra">
      {#if siguiente}
        <Cifra texto={horaDe(empezado ? siguiente.fin : siguiente.inicio)} />
        {#if empezado}<span class="unidad">hasta</span>{/if}
      {:else}
        <Cifra texto={String(hoy.length)} /><span class="unidad">{hoy.length === 1 ? 'evento' : 'eventos'}</span>
      {/if}
    </div>
    <div class="pie">
      <span>{siguiente ? siguiente.titulo : hoy.length ? hoy.map((e) => e.titulo).join(' · ') : 'Nada más hoy'}</span>
      {#if siguiente && hoy.length > 1}<span>+{hoy.length - 1}</span>{/if}
      <span class="estado-pie"><EstadoFuente {dato} /></span>
    </div>
    {#if completo}
      <div class="dias">
        {#each dias as d (d.fecha)}
          <section>
            <h3>{nombreDia(d.fecha, estado.ahora)}</h3>
            {#each d.eventos as e, i (i)}
              <div class="evento">
                <span class="punto" style:background={e.color}></span>
                <span class="hora">{e.todo_el_dia ? 'Todo el día' : horaDe(e.inicio)}</span>
                <span class="nombre">{e.titulo}</span>
              </div>
            {/each}
          </section>
        {:else}
          <p class="secundario">Nada en los próximos 7 días</p>
        {/each}
      </div>
    {/if}
  {/if}
</div>

<style>
  .dias { border-top: 1px solid var(--borde); padding-top: clamp(8px, 2cqh, 20px); overflow: hidden;
    display: flex; flex-direction: column; gap: clamp(8px, 2cqh, 18px); font-size: clamp(13px, 3cqmin, 22px); }
  h3 { margin: 0 0 4px; font-size: 1em; font-weight: 600; }
  h3::first-letter { text-transform: uppercase; }
  .evento { display: grid; grid-template-columns: auto 6.5em 1fr; align-items: center; gap: 10px; }
  .punto { width: .6em; height: .6em; border-radius: 50%; }
  .hora { color: var(--secundario); }
  .nombre { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .estado-pie { display: none; }
  @container modulo (max-height: 120px) { .titulo { display: none; } .estado-pie { display: inline; } }
  @container modulo (max-height: 420px) { .dias { display: none; } }
</style>
