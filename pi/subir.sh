#!/bin/sh
# Se ejecuta EN EL PC (Linux, macOS o Git Bash en Windows), desde cualquier carpeta:
#   PI=usuario@192.168.1.50 sh pi/subir.sh
# (Git Bash no resuelve nombres .local; con la IP funciona siempre.)
# Compila la web y copia servidor, web y pi/ a ~/dashboard en la Pi. No toca datos/ de la Pi.
set -e
if [ -z "$PI" ]; then
  echo "Indica la Pi: PI=usuario@ip-o-nombre sh pi/subir.sh" >&2
  exit 1
fi
cd "$(dirname "$0")/.."
(cd web && npm ci && npm run build)
tar -czf - --exclude=.venv --exclude='*.egg-info' --exclude=__pycache__ --exclude=.pytest_cache --exclude=tests \
  servidor web/dist pi \
  | ssh "$PI" 'mkdir -p ~/dashboard && cd ~/dashboard && rm -rf web/dist && tar -xzf -'
ssh -t "$PI" 'if systemctl cat dashboard-servidor >/dev/null 2>&1; then sudo systemctl restart dashboard-servidor dashboard-kiosko; else echo "Primera vez: ejecuta en la Pi  sh ~/dashboard/pi/instalar.sh"; fi'
