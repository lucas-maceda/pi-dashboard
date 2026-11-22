# Montar el dashboard en la Raspberry Pi

Probado en una Pi 3B con una pantalla táctil de 7" (1024×600, HDMI + táctil por USB). Debería ir igual en una Pi 3B+, 4 o 5. Raspberry Pi OS Lite de 64 bits (Trixie), sin escritorio: Chromium en modo kiosko dentro de `cage` (un compositor Wayland mínimo que solo enseña una app a pantalla completa).

Los archivos de la Pi están en [`pi/`](../pi/): dos servicios `systemd` (plantillas), `instalar.sh` (se ejecuta en la Pi) y `subir.sh` (se ejecuta en el PC). `instalar.sh` rellena los servicios con el usuario y la carpeta reales, así que vale cualquier nombre de usuario.

En los ejemplos, la Pi se llama `dashboard`, el usuario es `pi` y su IP es `192.168.1.50`: cámbialos por los tuyos.

## 1. Grabar la tarjeta (en el PC)

1. Instala y abre **Raspberry Pi Imager**.
2. Dispositivo: tu modelo (por ejemplo **Raspberry Pi 3**). Sistema: *Raspberry Pi OS (other)* → **Raspberry Pi OS Lite (64-bit)**. Almacenamiento: la microSD.
3. En la personalización:
   - Nombre del equipo: **`dashboard`**
   - Un usuario (por ejemplo **`pi`**) y una contraseña
   - Wi-Fi de casa **de 2,4 GHz** (la Pi 3B no ve las de 5 GHz), y tu país
   - Tu zona horaria y tu teclado (el reloj y el calendario usan la hora del sistema)
   - Servicios: **activar SSH** (con contraseña)
4. Graba.

## 2. Primer arranque

1. Mete la tarjeta, conecta la pantalla (HDMI y el micro-USB del táctil a un USB de la Pi) y por último la alimentación (cargador USB-C → cable micro-USB).
2. Espera 2 o 3 minutos (el primer arranque reinicia una vez).
3. Desde el PC (PowerShell o Git Bash):
   ```
   ssh pi@dashboard.local
   ```
4. Ya en la Pi:
   ```
   sudo apt update && sudo apt full-upgrade -y
   cat /sys/class/drm/*HDMI*/modes      # resoluciones que anuncia la pantalla (la primera es la que usa)
   vcgencmd get_throttled               # 0x0 = la alimentación va bien
   ```

Si no se conecta al Wi-Fi (en pantalla sale `127.0.1.1`): conecta un cable de red, entra por SSH y, en una sesión con `ssh -t`, `sudo nmcli --ask device wifi connect "<red>"`. Si pide la contraseña una y otra vez, es que la contraseña no es la buena (en el PC: `netsh wlan show profile name="<red>" key=clear`).

`sudo` pide contraseña (Imager ya no deja el primer usuario sin ella), así que los comandos con `sudo` necesitan una terminal: `ssh -t`.

## 3. Subir la app (en el PC)

Hace falta Node.js 20.19 o más en el PC (para compilar la web), `ssh` y `tar` (en Windows, desde Git Bash).

```
cd pi-dashboard
PI=pi@192.168.1.50 sh pi/subir.sh            # compila la web y copia servidor, web y pi/ a ~/dashboard
scp -r datos pi@192.168.1.50:dashboard/       # opcional, solo la primera vez: tu layout y tus cuentas del PC
```

Si prefieres no compilar en el PC, también puedes clonar el repo directamente en la Pi como `~/dashboard`, instalar Node.js allí y ejecutar `cd web && npm ci && npm run build` (en una Pi 3B tarda unos minutos).

## 4. Instalar (en la Pi)

```
sh ~/dashboard/pi/instalar.sh
```

Instala `cage`, `chromium` y el entorno de Python, y deja en marcha los dos servicios. La pantalla debe enseñar el dashboard en menos de un minuto, y desde el PC se abre `http://dashboard.local`.

## 5. Comprobar

- En el PC, `http://dashboard.local`: ⚙ → Cuentas. Si hay que volver a conectar una cuenta, al volver de Google o Spotify la página fallará (apunta a `127.0.0.1`): copia su dirección completa y pégala en «Si la página de vuelta no carga».
- Toca la pantalla: deslizar entre pantallas, abrir un widget en grande.
- Una hora con todos los widgets puestos y mirar memoria y CPU:
  ```
  free -h
  top -bn1 | head -15
  vcgencmd get_throttled
  ```

## Actualizar más adelante

En el PC: `PI=pi@192.168.1.50 sh pi/subir.sh`. Copia el código nuevo y reinicia los dos servicios (pide la contraseña de `sudo`).

## Si algo falla

- **Ver qué pasa:** `journalctl -u dashboard-servidor -e` y `journalctl -u dashboard-kiosko -e`.
- **Resolución mal o pantalla negra:** añade al final de la única línea de `/boot/firmware/cmdline.txt` algo como ` video=HDMI-A-1:1024x600@60` (con la resolución real) y reinicia.
- **El táctil no coincide con lo que se toca** (girado o espejo): se corrige con una regla de `udev` (`LIBINPUT_CALIBRATION_MATRIX`); se mira cuando pase.
- **Rayo amarillo o `get_throttled` distinto de `0x0`:** el cable micro-USB es demasiado fino o largo. Cambia de cable.
- **Tarjeta que no graba** («error de medios» en Imager): puede estar muerta aunque Windows la vea. Una microSD que se estropea se queda en solo lectura o no guarda lo que se escribe.
- **`dashboard.local` no responde desde el PC** (Git Bash no resuelve `.local`; PowerShell a veces solo por IPv6): prueba con la IP de la Pi (`hostname -I` en la Pi, o en el router).
