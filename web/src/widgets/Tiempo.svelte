<script>
  import { describirClima } from '../lib/clima.js'
  import EstadoFuente from '../components/EstadoFuente.svelte'
  import Cifra from '../components/Cifra.svelte'
  import Regla from '../components/Regla.svelte'
  let { widget, dato, completo } = $props()
  const ubicacion = $derived(widget.config.ubicacion)
  const t = $derived(dato?.dato)
  const actual = $derived(t ? describirClima(t.actual.codigo, t.actual.es_dia) : null)
  const hoy = $derived(t?.dias?.[0])
  const r = Math.round
  // Dónde cae la temperatura de ahora entre la mínima y la máxima de hoy.
  const posicion = $derived(hoy && hoy.max > hoy.min ? (t.actual.temp - hoy.min) / (hoy.max - hoy.min) : 0.5)
  const semana = $derived(t ? { min: Math.min(...t.dias.map((d) => d.min)), max: Math.max(...t.dias.map((d) => d.max)) } : null)
  const pct = (v) => ((v - semana.min) / Math.max(1, semana.max - semana.min)) * 100
  const dia = (fecha, i) => i === 0 ? 'Hoy'
    : new Date(fecha + 'T12:00').toLocaleDateString('es-ES', { weekday: 'short' }).replace('.', '')
</script>

<div class="widget tiempo" class:completo data-tono={actual?.tono ?? 'nubes'} data-noche={t && !t.actual.es_dia ? '' : undefined}>
  {#if !ubicacion}
    <p class="secundario">Elige una ciudad en ajustes ⚙</p>
  {:else if !t && dato?.estado === 'error'}
    <p class="secundario">No se pudo cargar el tiempo de {ubicacion.nombre} <EstadoFuente {dato} /></p>
  {:else if !t}
    <p class="secundario">Cargando el tiempo de {ubicacion.nombre}…</p>
  {:else}
    <div class="titulo">{ubicacion.nombre} <EstadoFuente {dato} /></div>
    <div class="cifra"><Cifra texto={String(r(t.actual.temp))} /><span class="unidad">°C</span></div>
    {#if hoy}
      <div class="extra"><Regla tipo="linea" valor={posicion} izquierda="Mín {r(hoy.min)}°" derecha="Máx {r(hoy.max)}°" /></div>
    {/if}
    <div class="pie"><span>{actual.texto}</span></div>
    {#if completo}
      <ul class="dias">
        {#each t.dias as d, i}
          {@const tono = describirClima(d.codigo).tono}
          <li>
            <span class="nombre">{dia(d.fecha, i)}</span>
            <span class="min">{r(d.min)}°</span>
            <span class="pista"><span class="tramo" data-color={tono}
              style:left="{pct(d.min)}%" style:width="{Math.max(4, pct(d.max) - pct(d.min))}%"></span></span>
            <span class="max">{r(d.max)}°</span>
          </li>
        {/each}
      </ul>
    {/if}
  {/if}
</div>

<style>
  .dias { list-style: none; margin: 0; padding: clamp(8px, 2cqh, 20px) 0 0; border-top: 1px solid var(--borde);
    display: flex; flex-direction: column; gap: clamp(4px, 1.4cqh, 14px); font-size: clamp(13px, 3.2cqmin, 24px); }
  .dias li { display: grid; grid-template-columns: 4em 2.5em 1fr 2.5em; align-items: center; gap: 12px; }
  .nombre::first-letter { text-transform: uppercase; }
  .min { color: var(--secundario); text-align: right; }
  .pista { position: relative; height: 5px; border-radius: 3px; background: color-mix(in srgb, var(--texto) 10%, transparent); }
  .tramo { position: absolute; top: 0; bottom: 0; border-radius: 3px; background: var(--color); }
  /* Cada día lleva el color de su tiempo: la previsión se lee por colores. */
  [data-color='sol'] { --color: var(--clima-sol); }
  [data-color='noche'] { --color: var(--clima-noche); }
  [data-color='nubes'] { --color: var(--clima-nubes); }
  [data-color='niebla'] { --color: var(--clima-niebla); }
  [data-color='lluvia'] { --color: var(--clima-lluvia); }
  [data-color='nieve'] { --color: var(--clima-nieve); }
  [data-color='tormenta'] { --color: var(--clima-tormenta); }
  @container modulo (max-height: 220px) { .extra { display: none; } }
  @container modulo (max-height: 120px) { .titulo { display: none; } }
  @container modulo (max-height: 420px) { .dias { display: none; } }
</style>
