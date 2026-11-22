<script>
  import { onDestroy } from 'svelte'
  import { estado } from '../lib/conexion.svelte.js'
  import { vigente, faltan, horaReinicio, nivel, cruzoReinicio, viejo } from '../lib/usoIA.js'
  import { haceCuanto, horaODia } from '../lib/formato.js'
  import EstadoFuente from '../components/EstadoFuente.svelte'
  import Cifra from '../components/Cifra.svelte'
  let { dato, completo } = $props()
  const c = $derived(dato?.estado === 'sin_conectar' ? null : dato?.dato)
  const sesion = $derived(c ? vigente(c.sesion, estado.ahora) : null)
  const semana = $derived(c ? vigente(c.semana, estado.ahora) : null)
  const tono = $derived(c?.sesion ? nivel(Math.round(sesion.usado)) : null)
  const rayitas = (usado) => Math.max(0, Math.min(10, Math.round(usado / 10)))
  const atrasado = $derived(c ? viejo(c.recibido, estado.ahora) : false)
  const bloques = $derived(c ? [
    { nombre: 'Sesión de 5 h', bruto: c.sesion, v: sesion, nueva: 'sesión nueva' },
    { nombre: 'Semana', bruto: c.semana, v: semana, nueva: 'semana nueva' },
  ] : [])

  // Parpadeo cuando la sesión o la semana llegan a su reinicio.
  let parpadeo = $state(false)
  let antes = null
  let temporizador = null
  $effect(() => {
    const ahora = estado.ahora
    if (antes != null && (cruzoReinicio(c?.sesion, antes, ahora) || cruzoReinicio(c?.semana, antes, ahora))) {
      parpadeo = true
      clearTimeout(temporizador)
      temporizador = setTimeout(() => (parpadeo = false), 3000)
    }
    antes = ahora
  })
  onDestroy(() => clearTimeout(temporizador))
</script>

{#snippet barra(usado)}
  <span class="barra" aria-hidden="true">
    {#each Array(10) as _, i (i)}<i class:llena={i < rayitas(usado)}></i>{/each}
  </span>
{/snippet}

{#snippet detalle(bruto, v, nueva)}
  {#if !bruto}sin datos
  {:else if v.reiniciada}{nueva}
  {:else}se reinicia en {faltan(v.reinicio, estado.ahora)} · {horaReinicio(v.reinicio, estado.ahora)}{/if}
{/snippet}

<div class="widget uso" class:completo class:parpadeo data-tono={tono ?? undefined}>
  {#if dato?.estado === 'sin_conectar'}
    <p class="secundario">Aún no ha llegado ningún dato del PC</p>
    {#if completo}<p class="secundario">Configúralo desde el PC en ⚙ → Cuentas → Uso de IA</p>{/if}
  {:else if !c && dato?.estado === 'error'}
    <p class="secundario">No se pudo leer el uso de IA <EstadoFuente {dato} /></p>
  {:else if !c}
    <p class="secundario">Cargando el uso de IA…</p>
  {:else if completo}
    <div class="titulo">Uso de IA <EstadoFuente {dato} /></div>
    <div class="bloques">
      {#each bloques as b (b.nombre)}
        <section class="bloque">
          <h3>{b.nombre}</h3>
          {#if b.bruto}
            {@render barra(b.v.usado)}
            <div class="pct">{Math.round(b.v.usado)} %</div>
          {:else}
            <div class="pct">–</div>
          {/if}
          <div class="detalle">{@render detalle(b.bruto, b.v, b.nueva)}</div>
        </section>
      {/each}
    </div>
    <p class="secundario fin">dato de las {horaODia(c.recibido, estado.ahora)} <EstadoFuente {dato} /></p>
  {:else}
    <div class="titulo">IA · sesión <EstadoFuente {dato} />
      {#if atrasado}<span class="desfasado">{haceCuanto(c.recibido, estado.ahora)}</span>{/if}</div>
    {#if c.sesion}
      <div class="cifra"><Cifra texto={String(Math.round(sesion.usado))} /><span class="unidad">%</span></div>
    {:else}
      <div class="cifra"><span class="secundario">sin datos</span></div>
    {/if}
    <div class="pie"><span>{@render detalle(c.sesion, sesion, 'sesión nueva')}</span></div>
    <div class="semana">
      {#if c.semana}
        {@render barra(semana.usado)}
        <span>{Math.round(semana.usado)} % semana</span>
        {#if semana.reinicio}<span class="hora">{horaReinicio(semana.reinicio, estado.ahora)}</span>{/if}
      {:else}
        <span>semana sin datos</span>
      {/if}
    </div>
  {/if}
</div>

<style>
  .semana { display: flex; align-items: center; gap: 10px; font-size: clamp(11px, 4.2cqmin, 24px); color: var(--secundario); }
  .hora { margin-left: auto; }
  .barra { display: inline-flex; gap: 3px; }
  .barra i { width: clamp(3px, 1.6cqmin, 10px); height: clamp(8px, 4cqmin, 22px); border-radius: 2px;
    background: color-mix(in srgb, var(--texto) 15%, transparent); }
  .barra i.llena { background: var(--acento); }
  .bloques { flex: 1; min-height: 0; display: grid; grid-template-columns: 1fr 1fr; gap: 24px; align-items: center; }
  .bloque { display: flex; flex-direction: column; gap: 12px; padding: 16px; border-radius: 16px; background-color: color-mix(in srgb, var(--texto) 4%, transparent); }
  .bloque h3 { margin: 0; font-size: 20px; font-weight: 600; }
  .bloque .barra { gap: 5px; }
  .bloque .barra i { flex: 1; width: auto; height: 22px; }
  .pct { font-size: 56px; font-weight: 600; line-height: 1; }
  .detalle { color: var(--secundario); font-size: 18px; }
  .fin { margin: 0; }
  @container modulo (max-height: 200px) { .semana { display: none; } }
  @container modulo (max-height: 110px) { .pie { display: none; } }
</style>
