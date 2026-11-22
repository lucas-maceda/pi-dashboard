<script>
  import { onDestroy } from 'svelte'
  import { estado, enviar } from '../lib/conexion.svelte.js'
  import { segundosRestantes, formatoMMSS, NOMBRE_FASE } from '../lib/pomodoro.js'
  import Cifra from '../components/Cifra.svelte'
  import Regla from '../components/Regla.svelte'
  import Icono from '../components/Icono.svelte'
  let { completo } = $props()
  let ahora = $state(Date.now() / 1000)
  let parpadeo = $state(false)
  let faseAnterior = null
  let temporizadorParpadeo = null
  const p = $derived(estado.pomodoro)
  const corriendo = $derived(!!p?.corriendo)
  // El reloj local solo hace falta mientras corre la cuenta atrás.
  $effect(() => {
    if (!corriendo) return
    ahora = Date.now() / 1000
    const t = setInterval(() => (ahora = Date.now() / 1000), 250)
    return () => clearInterval(t)
  })
  $effect(() => {
    const fase = p?.fase
    if (faseAnterior && fase !== faseAnterior) {
      parpadeo = true
      clearTimeout(temporizadorParpadeo)
      temporizadorParpadeo = setTimeout(() => (parpadeo = false), 3000)
    }
    faseAnterior = fase
  })
  onDestroy(() => clearTimeout(temporizadorParpadeo))
  const orden = (o) => enviar({ accion: 'pomodoro', orden: o })
  const restante = $derived(p ? segundosRestantes(p, ahora, estado.desfase) : 0)
  const total = $derived((p?.duraciones?.[p?.fase] ?? 0) * 60)
  const avance = $derived(total > 0 ? 1 - restante / total : 0)
</script>

{#if p}
  <div class="widget pomodoro" class:completo class:parpadeo data-fase={p.fase}>
    <div class="titulo">{NOMBRE_FASE[p.fase]}</div>
    <div class="cifra"><Cifra texto={formatoMMSS(restante)} /><span class="unidad">min</span></div>
    <div class="extra"><Regla valor={avance} /></div>
    <div class="pie">
      <span>{p.ciclos} {p.ciclos === 1 ? 'hecho' : 'hechos'}</span>
      <span class="botones">
        {#if completo}
          <button onclick={() => orden('reiniciar')} aria-label="Reiniciar"><Icono nombre="reiniciar" /></button>
        {/if}
        <button onclick={() => orden('saltar')} aria-label="Saltar fase"><Icono nombre="saltar" /></button>
        {#if p.corriendo}
          <button class="principal" onclick={() => orden('pausar')} aria-label="Pausar"><Icono nombre="pausar" /></button>
        {:else}
          <button class="principal" onclick={() => orden('iniciar')} aria-label="Empezar"><Icono nombre="empezar" /></button>
        {/if}
      </span>
    </div>
  </div>
{/if}

<style>
  @container modulo (max-height: 230px) { .extra { display: none; } }
  @container modulo (max-height: 130px) { .titulo { display: none; } }
</style>
