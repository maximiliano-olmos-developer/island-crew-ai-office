#!/bin/bash
# Apaga la oficina de forma ordenada (no apaga Ollama, que puede usar otra app).
cd "$(dirname "$0")/.."
if [ -f data/office.pid ] && kill -0 "$(cat data/office.pid)" 2>/dev/null; then
  kill -TERM "$(cat data/office.pid)"; sleep 2; rm -f data/office.pid; echo "Oficina detenida."
else
  PIDS=$(lsof -tiTCP:8765 -sTCP:LISTEN 2>/dev/null || true)
  if [ -n "$PIDS" ]; then kill -TERM $PIDS; echo "Oficina detenida."; else echo "La oficina no estaba en marcha."; fi
fi
for a in "$@"; do
  [ "$a" = "--ia" ] && { pkill -f "ollama serve" && echo "IA local (Ollama) detenida."; }
  [ "$a" = "--centralita" ] && command -v colima >/dev/null && { colima stop -p ico && echo "Centralita (Asterisk + VM) detenida."; }
done
true
