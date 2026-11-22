<script>
  import { enviar } from '../lib/conexion.svelte.js'
  import { progresoActual, minSeg, volumenNuevo } from '../lib/spotify.js'
  import EstadoFuente from '../components/EstadoFuente.svelte'
  import Regla from '../components/Regla.svelte'
  import Icono from '../components/Icono.svelte'
  let { dato, completo } = $props()
  const s = $derived(dato?.estado === 'sin_conectar' ? null : dato?.dato)
  const hayCancion = $derived(!!(s?.activo && s.titulo))

  // El progreso solo se mueve a pantalla completa y mientras suena.
  let ahora = $state(Date.now())
  const sonando = $derived(!!s?.sonando)
  $effect(() => {
    if (!completo || !sonando) return
    ahora = Date.now()
    const t = setInterval(() => (ahora = Date.now()), 1000)
    return () => clearInterval(t)
  })
  const progreso = $derived(s ? progresoActual(s, dato.actualizado_en, ahora) : 0)

  // Volumen local (optimista): se fija al pulsar y se reajusta cuando llega el valor del servidor.
  let vol = $state(null)
  $effect(() => { vol = s?.volumen ?? null })
  const cambiarVolumen = (delta) => {
    vol = volumenNuevo(vol, delta)
    orden('volumen', vol)
  }
  const orden = (o, valor) => enviar({ accion: 'spotify', orden: o, valor })
</script>

<div class="widget spotify" class:completo data-tinte={s?.color ? '' : undefined} style:--tinte={s?.color ?? null}>
  {#if dato?.estado === 'sin_conectar'}
    <p class="secundario">Conecta Spotify desde el PC</p>
  {:else if !s && dato?.estado === 'error'}
    <p class="secundario">No se pudo leer Spotify <EstadoFuente {dato} /></p>
  {:else if !s}
    <p class="secundario">Cargando Spotify…</p>
  {:else}
    <div class="titulo">Spotify <EstadoFuente {dato} /></div>
    <div class="cuerpo">
      {#if hayCancion && s.caratula}<img class="caratula" src={s.caratula} alt="" />{/if}
      <div class="texto">
        <div class="cancion">{hayCancion ? s.titulo : 'Nada sonando'}</div>
        {#if hayCancion}<div class="artista">{s.artista}</div>{/if}
      </div>
    </div>
    {#if completo && hayCancion}
      <div class="extra">
        <Regla tipo="linea" valor={progreso / s.duracion_ms} izquierda={minSeg(progreso)} derecha={minSeg(s.duracion_ms)} />
      </div>
    {/if}
    <div class="pie">
      <span>{s.activo ? (s.dispositivo ?? '') : 'Sin dispositivo activo'}</span>
      <span class="estado-pie"><EstadoFuente {dato} /></span>
      <span class="botones">
        <button disabled={!s.activo} onclick={() => orden('anterior')} aria-label="Anterior"><Icono nombre="anterior" /></button>
        {#if s.sonando}
          <button class="principal" onclick={() => orden('pausar')} aria-label="Pausar"><Icono nombre="pausar" /></button>
        {:else}
          <button class="principal" disabled={!s.activo} onclick={() => orden('reproducir')} aria-label="Reproducir"><Icono nombre="empezar" /></button>
        {/if}
        <button disabled={!s.activo} onclick={() => orden('siguiente')} aria-label="Siguiente"><Icono nombre="siguiente" /></button>
      </span>
    </div>
    {#if completo && s.activo && s.permite_volumen && vol != null}
      <div class="volumen botones">
        <button disabled={vol <= 0} onclick={() => cambiarVolumen(-10)} aria-label="Bajar volumen"><Icono nombre="volumen-menos" /></button>
        <div class="regla"><Regla valor={vol / 100} /></div>
        <button disabled={vol >= 100} onclick={() => cambiarVolumen(10)} aria-label="Subir volumen"><Icono nombre="volumen-mas" /></button>
      </div>
    {/if}
  {/if}
</div>

<style>
  .cuerpo { flex: 1 1 0; min-height: 0; display: flex; align-items: center; gap: clamp(8px, 4cqmin, 36px); }
  .caratula { height: 100%; aspect-ratio: 1; object-fit: cover; border-radius: clamp(6px, 3cqmin, 18px);
    border: 1px solid var(--borde); flex-shrink: 0; }
  .texto { min-width: 0; display: flex; flex-direction: column; gap: clamp(2px, 1cqh, 10px); }
  .cancion { font-weight: 600; font-size: clamp(13px, 7cqmin, 52px); line-height: 1.15;
    display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .artista { color: var(--secundario); font-size: clamp(11px, 4.5cqmin, 30px);
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .volumen { align-items: center; }
  .volumen .regla { flex: 1; }
  .estado-pie { display: none; }
  @container modulo (max-height: 150px) { .titulo { display: none; } .estado-pie { display: inline; } }
  @container modulo (max-width: 230px) { .caratula { display: none; } }
</style>
