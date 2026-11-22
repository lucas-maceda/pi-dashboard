<script>
  import { enviar, estado } from '../lib/conexion.svelte.js'
  import BuscadorCiudad from './BuscadorCiudad.svelte'
  import { alternarCalendario, calendarioMarcado } from '../lib/calendario.js'
  let { widget, alCerrar } = $props()
  let calendarios = $state([])
  let errorCalendarios = $state('')
  let listas = $state([])
  let errorListas = $state('')
  // Valores simples: el efecto solo se repite si cambian de verdad, no con cada cambio del layout.
  const tipo = $derived(widget.tipo)
  const cuenta = $derived(widget.config.cuenta)
  const elegidos = $derived(widget.config.calendarios ?? [])

  $effect(() => {
    const c = cuenta
    calendarios = []
    errorCalendarios = ''
    if (tipo !== 'calendario' || !c) return
    let vigente = true
    fetch(`/api/calendarios?cuenta=${encodeURIComponent(c)}`)
      .then(async (r) => {
        const lista = r.ok ? await r.json() : null
        if (!vigente) return
        if (lista) calendarios = lista
        else errorCalendarios = 'No se pudieron cargar los calendarios'
      })
      .catch(() => { if (vigente) errorCalendarios = 'No se pudieron cargar los calendarios' })
    return () => { vigente = false }
  })

  $effect(() => {
    const c = cuenta
    listas = []
    errorListas = ''
    if (tipo !== 'tareas' || !c) return
    let vigente = true
    fetch(`/api/listas-tareas?cuenta=${encodeURIComponent(c)}`)
      .then(async (r) => {
        const cuerpo = await r.json().catch(() => null)
        if (!vigente) return
        if (r.ok) listas = Array.isArray(cuerpo) ? cuerpo : []
        else errorListas = cuerpo?.detail || 'No se pudieron cargar las listas'
      })
      .catch(() => { if (vigente) errorListas = 'No se pudieron cargar las listas' })
    return () => { vigente = false }
  })

  function elegirCuenta(valor) {
    const limpiar = widget.tipo === 'calendario' ? { calendarios: [] }
      : widget.tipo === 'tareas' ? { lista: null, nombreLista: null } : {}
    configurar({ cuenta: valor || null, ...limpiar })
  }

  const OPCIONES = { foco: [15, 20, 25, 30, 45, 50, 60], descanso: [3, 5, 10, 15], largo: [10, 15, 20, 30], cada: [2, 3, 4, 5, 6] }
  const ETIQUETAS = { foco: 'Foco (min)', descanso: 'Descanso (min)', largo: 'Descanso largo (min)', cada: 'Descanso largo cada (focos)' }

  const configurar = (config) => enviar({ accion: 'configurar_widget', widget: widget.id, config })
</script>

<div class="panel">
  <h2>Ajustes del widget</h2>
  {#if widget.tipo === 'reloj'}
    <label><input type="checkbox" checked={widget.config.formato24}
      onchange={(e) => configurar({ formato24: e.currentTarget.checked })} /> Formato 24 h</label>
    <label><input type="checkbox" checked={widget.config.segundos}
      onchange={(e) => configurar({ segundos: e.currentTarget.checked })} /> Mostrar segundos</label>
  {:else if widget.tipo === 'tiempo'}
    <p>Ciudad: <strong>{widget.config.ubicacion?.nombre ?? 'ninguna'}</strong></p>
    <BuscadorCiudad alElegir={(ubicacion) => configurar({ ubicacion })} />
  {:else if widget.tipo === 'pomodoro'}
    {#each Object.keys(OPCIONES) as clave (clave)}
      <label>{ETIQUETAS[clave]}
        <select value={estado.layout.pomodoro[clave]}
          onchange={(e) => enviar({ accion: 'configurar_pomodoro', valores: { [clave]: Number(e.currentTarget.value) } })}>
          {#each OPCIONES[clave] as v (v)}<option value={v}>{v}</option>{/each}
        </select>
      </label>
    {/each}
  {:else if widget.tipo === 'gmail' || widget.tipo === 'calendario' || widget.tipo === 'tareas'}
    <label>Cuenta
      <select value={cuenta ?? ''} onchange={(e) => elegirCuenta(e.currentTarget.value)}>
        <option value="">Elige una cuenta</option>
        {#each estado.cuentas.google as c (c)}<option value={c}>{c}</option>{/each}
      </select>
    </label>
    {#if !estado.cuentas.google.length}
      <p class="secundario">Primero conecta una cuenta de Google en «Cuentas» (desde el PC).</p>
    {/if}
    {#if widget.tipo === 'calendario' && cuenta}
      <p class="secundario">Calendarios (sin marcar ninguno se usa el principal):</p>
      {#if errorCalendarios}<p class="secundario">{errorCalendarios}</p>{/if}
      {#each calendarios as cal (cal.id)}
        <label class="calendario">
          <input type="checkbox" checked={calendarioMarcado(elegidos, cal)}
            onchange={() => configurar({ calendarios: alternarCalendario(elegidos, calendarios, cal.id) })} />
          <span class="punto" style:background={cal.color}></span>{cal.nombre}
        </label>
      {/each}
    {/if}
    {#if widget.tipo === 'tareas' && cuenta}
      <label>Lista
        <select value={widget.config.lista ?? ''}
          onchange={(e) => {
            const l = listas.find((x) => x.id === e.currentTarget.value)
            configurar({ lista: l?.id ?? null, nombreLista: l?.nombre ?? null })
          }}>
          <option value="">Elige una lista</option>
          {#each listas as l (l.id)}<option value={l.id}>{l.nombre}</option>{/each}
        </select>
      </label>
      {#if errorListas}<p class="secundario">{errorListas}</p>
      {:else if !listas.length}<p class="secundario">No hay listas en esta cuenta</p>{/if}
    {/if}
  {:else if widget.tipo === 'spotify'}
    <p>{estado.cuentas.spotify.length
      ? `Usa la cuenta de Spotify conectada (${estado.cuentas.spotify[0]}).`
      : 'Todavía no hay ninguna cuenta de Spotify: conéctala en «Cuentas» (desde el PC).'}</p>
  {/if}
  <button class="pildora" onclick={alCerrar}>Cerrar</button>
</div>

<style>
  .calendario { display: flex; align-items: center; gap: 8px; }
  .punto { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }
</style>
