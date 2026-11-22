<script>
  // Busca una ciudad en Open-Meteo (por el servidor) y devuelve { nombre, lat, lon }.
  let { alElegir } = $props()
  let busqueda = $state('')
  let resultados = $state([])
  let buscando = $state(false)

  async function buscar(e) {
    e.preventDefault()
    if (!busqueda.trim()) return
    buscando = true
    try {
      const r = await fetch(`/api/ciudades?q=${encodeURIComponent(busqueda)}`)
      resultados = r.ok ? await r.json() : []
    } finally {
      buscando = false
    }
  }
  function elegir(c) {
    alElegir({ nombre: c.nombre, lat: c.lat, lon: c.lon })
    resultados = []
  }
</script>

<form onsubmit={buscar}>
  <input bind:value={busqueda} placeholder="Busca una ciudad (desde el PC)" />
  <button class="pildora">{buscando ? '…' : 'Buscar'}</button>
</form>
{#each resultados as c (c.lat + ',' + c.lon)}
  <button class="pildora" onclick={() => elegir(c)}>{c.nombre} · {c.region}</button>
{/each}
