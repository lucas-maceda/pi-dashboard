<script>
  import { onDestroy } from 'svelte'
  import { estado } from '../lib/conexion.svelte.js'
  import { textoContador } from '../lib/gmail.js'
  import { horaODia } from '../lib/formato.js'
  import EstadoFuente from '../components/EstadoFuente.svelte'
  import Cifra from '../components/Cifra.svelte'
  let { widget, dato, completo } = $props()
  const cuenta = $derived(widget.config.cuenta)
  const g = $derived(dato?.estado === 'sin_conectar' ? null : dato?.dato)
  const ultimo = $derived(g?.mensajes?.[0])

  // Aviso visual cuando sube el número de no leídos.
  let parpadeo = $state(false)
  let anterior = null
  let cuentaAnterior = null
  let temporizador = null
  $effect(() => {
    // Al cambiar de cuenta no se compara con el número de la anterior.
    if (cuenta !== cuentaAnterior) {
      cuentaAnterior = cuenta
      anterior = null
    }
    const n = g?.no_leidos
    if (n == null) return
    if (anterior != null && n > anterior) {
      parpadeo = true
      clearTimeout(temporizador)
      temporizador = setTimeout(() => (parpadeo = false), 3000)
    }
    anterior = n
  })
  onDestroy(() => clearTimeout(temporizador))
</script>

<div class="widget gmail" class:completo class:parpadeo data-aviso={g?.no_leidos ? '' : undefined}>
  {#if !cuenta}
    <p class="secundario">Elige una cuenta en ajustes ⚙</p>
  {:else if dato?.estado === 'sin_conectar'}
    <p class="secundario">Conecta la cuenta desde el PC</p>
  {:else if !g && dato?.estado === 'error'}
    <p class="secundario">No se pudo leer el correo <EstadoFuente {dato} /></p>
  {:else if !g}
    <p class="secundario">Cargando el correo…</p>
  {:else}
    <div class="titulo">{cuenta} <EstadoFuente {dato} /></div>
    <div class="cifra"><Cifra texto={textoContador(g.no_leidos, g.hay_mas)} /><span class="unidad">sin leer</span></div>
    <div class="pie">
      <span>{ultimo ? `${ultimo.de} · ${horaODia(ultimo.fecha, estado.ahora)}` : 'Bandeja al día'}</span>
      <span class="estado-pie"><EstadoFuente {dato} /></span>
    </div>
    {#if completo && g.mensajes.length}
      <ul class="lista">
        {#each g.mensajes as m, i (i)}
          <li><span class="de">{m.de}</span><span class="hora">{horaODia(m.fecha, estado.ahora)}</span></li>
        {/each}
      </ul>
    {/if}
  {/if}
</div>

<style>
  .lista { list-style: none; margin: 0; padding: clamp(8px, 2cqh, 20px) 0 0; border-top: 1px solid var(--borde);
    display: flex; flex-direction: column; gap: clamp(4px, 1.2cqh, 12px); font-size: clamp(13px, 3.2cqmin, 24px);
    overflow: hidden; }
  .lista li { display: flex; justify-content: space-between; gap: 12px; }
  .de { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .hora { color: var(--secundario); flex-shrink: 0; }
  .estado-pie { display: none; }
  @container modulo (max-height: 120px) { .titulo { display: none; } .estado-pie { display: inline; } }
  @container modulo (max-height: 420px) { .lista { display: none; } }
</style>
