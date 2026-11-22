<script>
  import { onMount } from 'svelte'
  import { api } from '../lib/cuentas.js'
  import { estado } from '../lib/conexion.svelte.js'
  let { alCerrar } = $props()
  let fase = $state('cargando') // 'crear-pin' | 'pin' | 'panel' | 'sin-conexion'
  let ocupado = $state(false)
  let pin = $state('')
  let mensaje = $state('')
  let info = $state(null)
  let enlace = $state(null)
  let pegada = $state('')
  let tokenUso = $state('')
  let errorUso = $state('')
  let bloque = $state(null)
  const configUso = $derived(JSON.stringify({ url: location.origin, token: tokenUso }, null, 2))
  let clientes = $state({ google: { id: '', secreto: '' }, spotify: { id: '' } })

  // `solo`: el servicio cuyo formulario se refresca (los cambios sin guardar del otro se conservan);
  // `null` no toca ningún formulario; sin valor, los refresca todos (carga inicial).
  function rellenar(datos, solo) {
    info = datos
    if (solo === null) return
    if (!solo || solo === 'google') {
      clientes.google.id = datos.clientes.google?.id ?? ''
      clientes.google.secreto = ''
    }
    if (!solo || solo === 'spotify') clientes.spotify.id = datos.clientes.spotify?.id ?? ''
  }

  async function cargar() {
    try {
      rellenar(await api('GET', ''))
      fase = 'panel'
      api('GET', '/uso').then((r) => (tokenUso = r.token)).catch((e) => (errorUso = e.message))
    } catch (e) {
      if (e.estado !== 401) mensaje = e.message
      try {
        fase = (await api('GET', '/estado')).hay_pin ? 'pin' : 'crear-pin'
      } catch {
        mensaje = 'No se pudo hablar con el servidor'
        fase = 'sin-conexion'
      }
    }
  }
  onMount(cargar)

  async function hacer(accion) {
    if (ocupado) return
    ocupado = true
    mensaje = ''
    try {
      await accion()
    } catch (e) {
      mensaje = e.message
      if (e.estado === 401) fase = 'pin' // la sesión caducó: se pide el PIN otra vez
    } finally {
      ocupado = false
    }
  }
  const entrar = (e) => {
    e.preventDefault()
    hacer(async () => {
      await api('POST', fase === 'crear-pin' ? '/pin' : '/entrar', { pin })
      pin = ''
      await cargar()
    })
  }
  const guardarCliente = (servicio) => hacer(async () => {
    rellenar(await api('PUT', '/clientes', { servicio, ...clientes[servicio] }), servicio)
    mensaje = 'Cliente guardado'
  })
  const conectar = (servicio) => hacer(async () => {
    const { url } = await api('POST', `/${servicio}/conectar`)
    enlace = window.open(url, '_blank') ? null : url // si el navegador bloquea la pestaña, queda el enlace
    mensaje = enlace ? 'El navegador bloqueó la pestaña: usa el enlace' : 'Autoriza en la pestaña nueva y vuelve aquí'
  })
  const pegar = (e) => {
    e.preventDefault()
    hacer(async () => {
      const r = await api('POST', '/vuelta', { url: pegada })
      rellenar(r, null)
      pegada = ''
      mensaje = `Conectada: ${r.cuenta}`
    })
  }
  const copiar = async () => {
    try {
      if (window.isSecureContext && navigator.clipboard) await navigator.clipboard.writeText(configUso)
      else {
        // Por http en la red local no hay API del portapapeles: se selecciona y se copia a la antigua.
        getSelection().selectAllChildren(bloque)
        if (!document.execCommand('copy')) throw new Error('sin copiar')
      }
      mensaje = 'Copiado'
    } catch {
      try { getSelection().selectAllChildren(bloque) } catch { /* sin selección */ }
      mensaje = 'Selecciónalo y cópialo a mano'
    }
  }
  const quitar = (servicio, cuenta) => hacer(async () => {
    rellenar(await api('DELETE', `/${servicio}/${encodeURIComponent(cuenta)}`), null)
  })
</script>

<div class="panel cuentas">
  <h2>Cuentas</h2>
  {#if fase === 'cargando'}
    <p class="secundario">Cargando…</p>
  {:else if fase === 'sin-conexion'}
    <button class="pildora" onclick={cargar}>Reintentar</button>
  {:else if fase !== 'panel'}
    <form onsubmit={entrar}>
      <p>{fase === 'crear-pin' ? 'Elige un PIN de 4 a 8 cifras para proteger esta sección.' : 'Escribe el PIN.'}</p>
      <input type="password" inputmode="numeric" autocomplete="off" maxlength="8" bind:value={pin} aria-label="PIN" />
      <button class="pildora" disabled={ocupado}>{fase === 'crear-pin' ? 'Crear PIN' : 'Entrar'}</button>
    </form>
  {:else}
    <section>
      <h3>Google (Gmail y Calendario)</h3>
      <p class="secundario">Cliente OAuth «Aplicación de escritorio» de tu proyecto de Google Cloud (ver docs/cuentas.md).</p>
      <input placeholder="ID de cliente" bind:value={clientes.google.id} />
      <input type="password" bind:value={clientes.google.secreto}
        placeholder={info.clientes.google?.con_secreto ? 'Secreto guardado (vacío = no cambiarlo)' : 'Secreto de cliente'} />
      <button class="pildora" onclick={() => guardarCliente('google')} disabled={ocupado}>Guardar cliente</button>
      <ul>
        {#each estado.cuentas.google as c (c)}
          <li>{c} <button class="pildora" onclick={() => quitar('google', c)} disabled={ocupado}>Quitar</button></li>
        {/each}
      </ul>
      <button class="pildora" disabled={ocupado || !info.clientes.google} onclick={() => conectar('google')}>Conectar cuenta de Google</button>
    </section>
    <section>
      <h3>Spotify</h3>
      <p class="secundario">ID de cliente de tu app en el panel de desarrolladores de Spotify.</p>
      <input placeholder="ID de cliente" bind:value={clientes.spotify.id} />
      <button class="pildora" onclick={() => guardarCliente('spotify')} disabled={ocupado}>Guardar cliente</button>
      <ul>
        {#each estado.cuentas.spotify as c (c)}
          <li>{c} <button class="pildora" onclick={() => quitar('spotify', c)} disabled={ocupado}>Quitar</button></li>
        {/each}
      </ul>
      <button class="pildora" disabled={ocupado || !info.clientes.spotify} onclick={() => conectar('spotify')}>
        {estado.cuentas.spotify.length ? 'Cambiar de cuenta de Spotify' : 'Conectar Spotify'}</button>
    </section>
    {#if enlace}<a class="pildora" href={enlace} target="_blank" rel="noopener">Abrir la autorización</a>{/if}
    <section>
      <h3>Si la página de vuelta no carga</h3>
      <p class="secundario">Dirección de vuelta (regístrala en Google y en Spotify): <code>{info.vuelta}</code>.
        Si el servidor no corre en este PC, esa página fallará: copia su dirección completa y pégala aquí.</p>
      <form onsubmit={pegar}>
        <input bind:value={pegada} placeholder="{info.vuelta}?code=…&state=…" />
        <button class="pildora" disabled={ocupado}>Conectar</button>
      </form>
    </section>
    <section>
      <h3>Uso de IA</h3>
      <p class="secundario">Guarda esto en <code>~/.dashboard-uso.json</code> del PC.</p>
      {#if tokenUso}
        <pre bind:this={bloque}>{configUso}</pre>
        <button class="pildora" onclick={copiar}>Copiar</button>
      {:else}
        <p class="secundario">Token no disponible{errorUso ? `: ${errorUso}` : ''}</p>
      {/if}
      <p class="secundario">En el PC: copia <code>pc/statusline.py</code> y añade la status line (ver docs/uso-ia.md).</p>
    </section>
  {/if}
  {#if mensaje}<p class="mensaje">{mensaje}</p>{/if}
  <button class="pildora" onclick={alCerrar}>Cerrar</button>
</div>

<style>
  section { display: flex; flex-direction: column; gap: 8px; padding-top: 10px; border-top: 1px solid var(--borde); }
  h3 { margin: 0; font-size: 16px; }
  ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 6px; }
  li { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  code { user-select: all; }
  pre { margin: 0; padding: 8px; background: var(--relleno-suave); border-radius: 8px; user-select: all; overflow-x: auto; }
  .mensaje { color: var(--acento); margin: 0; }
  form { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
  form input { flex: 1; min-width: 200px; }
</style>
