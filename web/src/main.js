import { mount } from 'svelte'
import 'gridstack/dist/gridstack.min.css'
import './app.css'
import './temas/index.js' // carga el CSS de todos los temas
import App from './App.svelte'

mount(App, { target: document.getElementById('app') })

// En el kiosko de la Pi no se enseña el puntero
if (new URLSearchParams(location.search).has('kiosko')) document.documentElement.classList.add('kiosko')
