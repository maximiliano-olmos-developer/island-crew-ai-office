#!/bin/bash
# Arranca la oficina. Con ventana propia por defecto; «--sin-ventana» para dejarla como servicio 24/7.
cd "$(dirname "$0")/.."
[ -x .venv/bin/python ] || { echo "Primero ejecuta scripts/install.sh"; exit 1; }
if [ "${1:-}" = "--sin-ventana" ]; then
  nohup .venv/bin/python desktop/launcher.py --sin-ventana >> data/logs/office.log 2>&1 &
  sleep 3; scripts/status.sh
else
  open "$HOME/Applications/Island Crew IA CALL CENTER SOFTWARE AND HARDWARE.app" 2>/dev/null || nohup .venv/bin/python desktop/launcher.py >> data/logs/app.log 2>&1 &
  echo "Abriendo ISLAND CREW AI OFFICE…"
fi
