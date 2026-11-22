<script>
  import { onMount } from 'svelte'
  import Cifra from '../components/Cifra.svelte'
  let { widget, completo } = $props()
  let ahora = $state(new Date())
  onMount(() => {
    const t = setInterval(() => (ahora = new Date()), 1000)
    return () => clearInterval(t)
  })
  const dos = (n) => String(n).padStart(2, '0')
  const h24 = $derived(!!widget.config.formato24)
  const horas = $derived(h24 ? ahora.getHours() : (ahora.getHours() % 12) || 12)
  const hora = $derived(`${dos(horas)}:${dos(ahora.getMinutes())}`)
  const diaSemana = $derived(ahora.toLocaleDateString('es-ES', { weekday: 'long' }))
  const fecha = $derived(ahora.toLocaleDateString('es-ES', { day: 'numeric', month: 'long', year: 'numeric' }))
</script>

<div class="widget reloj" class:completo>
  <div class="titulo">{diaSemana}</div>
  <div class="cifra">
    <Cifra texto={hora} />
    {#if widget.config.segundos}<span class="unidad">{dos(ahora.getSeconds())}</span>{/if}
    {#if !h24}<span class="unidad">{ahora.getHours() < 12 ? 'AM' : 'PM'}</span>{/if}
  </div>
  <div class="pie"><span>{fecha}</span></div>
</div>

<style>
  .titulo::first-letter { text-transform: uppercase; }
  @container modulo (max-height: 120px) { .titulo { display: none; } }
</style>
