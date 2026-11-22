<script>
  import { onMount, untrack } from 'svelte'
  import { estado, conectar, datoDe } from './lib/conexion.svelte.js'
  import { temaQueToca } from './lib/tema.js'
  import { temaActivo } from './lib/temaActivo.svelte.js'
  import { temaPorId } from './temas/index.js'
  import { deslizable } from './lib/gestos.js'
  import { deslizar } from './lib/animaciones.js'
  import Rejilla from './components/Rejilla.svelte'
  import PantallaCompleta from './components/PantallaCompleta.svelte'
  import BarraAjustes from './components/BarraAjustes.svelte'
  import Catalogo from './components/Catalogo.svelte'
  import ConfigWidget from './components/ConfigWidget.svelte'
  import Cuentas from './components/Cuentas.svelte'
  import PanelTema from './components/PanelTema.svelte'

  let indice = $state(0)
  let abierto = $state(null)
  let editando = $state(false)
  let configurando = $state(null)
  let catalogoAbierto = $state(false)
  let cuentasAbiertas = $state(false)
  let temaAbierto = $state(false)
  let origen = $state(null)
  let oculto = $state(null) // id del widget cuya vista completa está abierta o cerrándose
  let dir = $state(1) // +1: hacia la pantalla siguiente; −1: hacia la anterior

  onMount(conectar)

  // estado.ahora se refresca cada 30 s: basta para cambiar de tema al amanecer y al anochecer.
  // Con el modo automático y ciudad elegida pero sin datos del sol aún, se mantiene el tema actual (sin parpadeo del de día).
  const idTema = $derived.by(() => {
    const tema = estado.layout?.tema
    const sol = datoDe('sol')?.dato
    if (tema?.auto && tema.ubicacion && sol === undefined) return untrack(() => temaActivo.id)
    return temaPorId(temaQueToca(tema, sol, new Date(estado.ahora))).id
  })
  $effect(() => {
    temaActivo.id = idTema
    document.documentElement.dataset.tema = idTema
  })

  const pantallas = $derived(estado.layout?.pantallas ?? [])
  const actual = $derived(Math.min(indice, Math.max(0, pantallas.length - 1)))
  const pantalla = $derived(pantallas[actual])
  const buscar = (id) => pantallas.flatMap((p) => p.widgets).find((w) => w.id === id)
  const widgetAbierto = $derived(abierto ? buscar(abierto) : null)
  const widgetConfigurando = $derived(configurando ? buscar(configurando) : null)

  function irA(i) {
    if (i === actual) return
    dir = i > actual ? 1 : -1
    indice = i
  }
  function alDeslizar(d) {
    if (d === 'izquierda' && actual < pantallas.length - 1) irA(actual + 1)
    else if (d === 'derecha' && actual > 0) irA(actual - 1)
  }
  function tocarWidget(id, rect = null) {
    if (editando) configurando = id
    else {
      origen = rect
      oculto = id
      abierto = id
    }
  }
  function alternarAjustes() {
    editando = !editando
    configurando = null
    catalogoAbierto = false
    cuentasAbiertas = false
    temaAbierto = false
  }
</script>

{#if !pantalla}
  <div class="aviso">Conectando…</div>
{:else}
  <main use:deslizable={{ activo: !editando && !widgetAbierto, alDeslizar }}>
    {#key pantalla.id}
      <!-- Svelte 5 evalúa los parámetros de out: al empezar la salida, cuando irA() ya cambió `dir`; por eso -dir sale hacia el lado correcto. -->
      <div class="pantalla" in:deslizar={{ hacia: dir }} out:deslizar={{ hacia: -dir }}>
        <Rejilla {pantalla} {editando} {oculto} alTocar={tocarWidget} />
      </div>
    {/key}
    <nav class="puntos">
      {#each pantallas as p, i (p.id)}
        <button class:activo={i === actual} onclick={() => irA(i)} aria-label={p.nombre}></button>
      {/each}
    </nav>
    <button class="engranaje pildora" onclick={alternarAjustes}>{editando ? 'Listo' : '⚙'}</button>
    {#if editando}
      <BarraAjustes {pantalla} indice={actual} total={pantallas.length}
        alAbrirCatalogo={() => (catalogoAbierto = true)} alAbrirCuentas={() => (cuentasAbiertas = true)} alAbrirTema={() => (temaAbierto = true)} alIr={irA} />
    {/if}
  </main>
  {#if widgetAbierto}
    <PantallaCompleta widget={widgetAbierto} {origen} alCerrar={() => (abierto = null)} alTerminarCierre={() => (oculto = null)} />
  {/if}
  {#if widgetConfigurando}
    <ConfigWidget widget={widgetConfigurando} alCerrar={() => (configurando = null)} />
  {/if}
  {#if catalogoAbierto}
    <Catalogo pantallaId={pantalla.id} alCerrar={() => (catalogoAbierto = false)} />
  {/if}
  {#if cuentasAbiertas}
    <Cuentas alCerrar={() => (cuentasAbiertas = false)} />
  {/if}
  {#if temaAbierto}
    <PanelTema alCerrar={() => (temaAbierto = false)} />
  {/if}
  {#if !estado.conectado}<div class="aviso">Reconectando…</div>{/if}
  {#if estado.error}<div class="aviso error">{estado.error}</div>{/if}
{/if}

<style>
  main { height: 100vh; position: relative; overflow: hidden; }
  .pantalla { position: absolute; inset: 0; }
  .puntos { position: fixed; bottom: 0; left: 0; right: 0; height: 28px; display: flex;
    justify-content: center; align-items: center; gap: 8px; }
  .puntos button { width: 8px; height: 8px; padding: 0; border: none; border-radius: 50%; background: color-mix(in srgb, var(--texto-fondo) 30%, transparent); }
  .puntos button.activo { background: var(--texto-fondo); width: 20px; border-radius: 4px; }
  .engranaje { position: fixed; bottom: 2px; right: 8px; z-index: 9; min-height: 24px; padding: 2px 12px;
    background: transparent; color: color-mix(in srgb, var(--texto-fondo) 55%, transparent); }
</style>
