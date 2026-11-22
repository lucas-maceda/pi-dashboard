#!/bin/sh
# Se ejecuta EN LA PI, con el usuario que vaya a usar el dashboard: sh ~/dashboard/pi/instalar.sh
# Instala lo necesario y deja en marcha dos servicios: el servidor (puerto 80) y el kiosko (Chromium a pantalla completa).
set -e
CARPETA="$(cd "$(dirname "$0")/.." && pwd)"
USUARIO="$(id -un)"
UID_USUARIO="$(id -u)"
cd "$CARPETA"
if [ ! -f web/dist/index.html ]; then
  echo "Falta la web compilada (web/dist). Súbela desde el PC con pi/subir.sh o compílala con: cd web && npm ci && npm run build" >&2
  exit 1
fi
sudo apt-get update
sudo apt-get install -y python3-venv curl cage chromium wlrctl
[ -d servidor/.venv ] || python3 -m venv servidor/.venv
servidor/.venv/bin/pip install -q -e servidor
for servicio in dashboard-servidor dashboard-kiosko; do
  sed -e "s#@USUARIO@#$USUARIO#g" -e "s#@CARPETA@#$CARPETA#g" -e "s#@UID@#$UID_USUARIO#g" \
    "pi/$servicio.service" | sudo tee "/etc/systemd/system/$servicio.service" >/dev/null
done
sudo systemctl daemon-reload
sudo systemctl set-default graphical.target
sudo systemctl enable dashboard-servidor dashboard-kiosko
sudo systemctl restart dashboard-servidor dashboard-kiosko
echo "Listo: http://$(hostname).local"
