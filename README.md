# pi-dashboard

Dashboard táctil de tipo *bento* para una Raspberry Pi con pantalla pequeña: reloj, tiempo, pomodoro, Gmail, Google Calendar, Google Tasks, Spotify y uso de IA, en pantallas que se cambian deslizando el dedo. Se configura desde el propio dashboard o desde cualquier navegador de la red de casa.

> **English:** a touch-friendly bento dashboard for a Raspberry Pi with a small screen (clock, weather, pomodoro, Gmail, Google Calendar, Google Tasks, Spotify and AI usage limits). FastAPI server + Svelte web app, shown full screen with Chromium in kiosk mode. The interface and the docs are in Spanish; the setup steps below work the same in any language.

## Qué hace

- **Widgets**: Reloj, Tiempo (Open-Meteo, sin clave), Pomodoro (compartido entre todas las pantallas que lo miren), Gmail (no leídos de «Principal»), Calendario, Tareas (se pueden marcar como hechas), Spotify (lo que suena y controles) y Uso de IA (límites de 5 h y semanal de tu asistente de terminal).
- **Varias pantallas** en una rejilla de 6×4: se añaden, se mueven y se cambian de tamaño desde ⚙. Al tocar un widget se abre a pantalla completa.
- **Temas**: Cristal, Bloques, Fósforo y Negro puro. Pueden cambiar solos de día a noche según el amanecer y el anochecer de tu ciudad.
- **Cuentas protegidas con PIN**: los clientes OAuth y los tokens se guardan solo en tu equipo (`datos/`), nunca en el repo.
- Pensado para ir fluido en una **Pi 3B**: sin `blur`, sin animaciones continuas y con un único proceso Python.

## Cómo está hecho

```
servidor/   FastAPI (Python 3.10+): API, WebSocket y conectores (Google, Spotify, Open-Meteo)
web/        Svelte 5 + Vite: la interfaz (widgets, temas, gestos)
pi/         instalación en la Pi: servicios systemd y scripts para subir e instalar
pc/         statusline.py: manda al dashboard el uso de tu asistente de IA (opcional)
docs/       guías: cuentas de Google y Spotify, montaje en la Pi, widget de uso de IA
datos/      (se crea al arrancar, fuera de git) layout, credenciales y tokens
```

El servidor guarda el estado (pantallas, widgets, pomodoro, tema) y consulta las fuentes de datos; la web lo recibe por WebSocket y solo pinta. Varias pantallas o navegadores abiertos a la vez ven siempre lo mismo.

## Requisitos

- **Python 3.10** o más.
- **Node.js 20.19** o más (solo para compilar la web; la Pi no lo necesita si compilas en el PC).
- Para la Pi: una Raspberry Pi (probado en una 3B) con Raspberry Pi OS Lite de 64 bits y una pantalla, mejor táctil. La interfaz está pensada para 1024×600, pero se adapta.

## Empezar en el PC

```bash
git clone https://github.com/lucas-maceda/pi-dashboard.git
cd pi-dashboard

# Servidor
cd servidor
python -m venv .venv
.venv/bin/pip install -e ".[dev]"            # Windows: .venv\Scripts\pip install -e ".[dev]"

# Web
cd ../web
npm ci
```

### Desarrollo (dos terminales)

```bash
# 1) servidor, en servidor/
.venv/bin/python -m uvicorn dashboard.app:crear_app --factory --port 8000 --reload
# 2) web con recarga en caliente, en web/
npm run dev                                   # → http://localhost:5173
```

En Windows, cambia `.venv/bin/python` por `.venv\Scripts\python`. Para verlo como en la pantalla, usa la emulación de dispositivo de las DevTools a 1024×600 con táctil.

### Probarlo como en la Pi (sin Vite)

```bash
cd web && npm run build
cd ../servidor && .venv/bin/python -m uvicorn dashboard.app:crear_app --factory --port 8000
# → http://127.0.0.1:8000
```

El servidor sirve la web compilada (`web/dist`). Con `?kiosko` en la dirección se oculta el botón «Cuentas», que es lo que abre la Pi.

## Conectar cuentas

Reloj, Tiempo y Pomodoro funcionan sin nada más. Para Gmail, Calendario, Tareas y Spotify hace falta crear tus propias credenciales (un proyecto de Google Cloud y una app de Spotify, gratis) y conectarlas desde ⚙ → **Cuentas**: los pasos están en **[docs/cuentas.md](docs/cuentas.md)**.

Para el widget de uso de IA: **[docs/uso-ia.md](docs/uso-ia.md)**.

## Montarlo en la Raspberry Pi

Guía completa en **[docs/pi.md](docs/pi.md)**. En resumen:

1. Graba Raspberry Pi OS Lite (64-bit) con Raspberry Pi Imager, con SSH y Wi-Fi activados.
2. Desde el PC: `PI=usuario@ip-de-la-pi sh pi/subir.sh` (compila la web y la copia a `~/dashboard`).
3. En la Pi: `sh ~/dashboard/pi/instalar.sh` (instala `cage`, Chromium y Python, y deja dos servicios en marcha).

La pantalla enseña el dashboard en Chromium a pantalla completa dentro de `cage` (un compositor Wayland mínimo), y el dashboard queda accesible en `http://<nombre-de-la-pi>.local` desde la red de casa.

## Configuración

Variables de entorno opcionales del servidor:

| Variable | Para qué | Por defecto |
| --- | --- | --- |
| `DASHBOARD_DATOS` | Carpeta de datos (layout, credenciales, tokens) | `datos/` en la raíz del repo |
| `DASHBOARD_URL_VUELTA` | Dirección de vuelta de OAuth | `http://127.0.0.1:8000/api/cuentas/vuelta` |

Si cambias el puerto o la dirección de vuelta, regístrala también en Spotify.

## Temas

Cada tema es una carpeta `web/src/temas/<id>/`:

- `tema.js`: ficha `{ id, nombre, franja: 'dia' | 'noche', cifras: 'puntos' | 'texto', widgets? }` (importa su CSS). Con `widgets`, un tema puede traer su propia versión de un widget.
- `tema.css`: todo dentro de `@scope ([data-tema="<id>"]) to ([data-tema]) { :scope { variables } … }`. Las variables disponibles y sus valores neutros están al principio de `web/src/app.css`.

Para añadir uno, crea la carpeta y añádelo a `TEMAS` en `web/src/temas/index.js`. Si va a correr en una Pi 3B, nada de `blur`, `backdrop-filter` ni animaciones continuas.

## Tests

```bash
cd servidor && .venv/bin/python -m pytest
cd web && npm test
```

## Seguridad

- La sección **Cuentas** pide un PIN de 4 a 8 cifras. **Créalo nada más arrancar**: mientras no exista, cualquiera de tu red podría crearlo.
- El servidor escucha en toda la red local (puerto 80 en la Pi) y no usa HTTPS: está pensado para la red de casa, no para exponerlo a internet.
- `datos/` guarda tokens de acceso a tus cuentas. No lo subas a ningún sitio.

## Licencia

[MIT](LICENSE)
