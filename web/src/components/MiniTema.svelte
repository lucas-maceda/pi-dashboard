<script>
  // Vista previa real: la miniatura lleva su propio data-tema y @scope hace que gane sobre el de la página.
  import Cifra from './Cifra.svelte'
  let { ficha, elegido, alElegir } = $props()
</script>

<button class="opcion" class:elegido onclick={alElegir} aria-pressed={elegido}>
  <span class="mini" data-tema={ficha.id}>
    <span class="tarjeta grande"><span class="titulo">Reloj</span><span class="c"><Cifra texto="18:42" modo={ficha.cifras} /></span></span>
    <span class="tarjeta"><span class="titulo">Tiempo</span><span class="c"><Cifra texto="14" modo={ficha.cifras} /></span></span>
    <span class="tarjeta"><span class="titulo">Foco</span><span class="c"><Cifra texto="25" modo={ficha.cifras} /></span></span>
  </span>
  <span class="nombre">{ficha.nombre}</span>
</button>

<style>
  .opcion { background: none; border: 2px solid transparent; border-radius: 14px; padding: 6px;
    display: flex; flex-direction: column; gap: 6px; align-items: center; color: var(--texto); }
  .opcion.elegido { border-color: var(--acento); }
  .mini { display: grid; width: 200px; aspect-ratio: 1024 / 600; padding: 7px; box-sizing: border-box; border-radius: 10px;
    background: var(--fondo-pagina), var(--fondo); color: var(--texto); font-family: var(--fuente);
    grid-template-columns: 1.3fr 1fr; grid-template-rows: 1fr 1fr; gap: 6px; overflow: hidden; }
  .tarjeta { background: var(--tarjeta); border: var(--tarjeta-borde); box-shadow: var(--tarjeta-sombra);
    border-radius: calc(var(--radio) / 2); padding: 6px; display: flex; flex-direction: column;
    min-height: 0; overflow: hidden; container: modulo / size; }
  .grande { grid-row: span 2; }
  .c { flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center; }
  .nombre { font-size: 14px; }
</style>
