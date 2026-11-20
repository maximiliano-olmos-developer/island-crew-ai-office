#!/bin/bash
# Restaura una copia. Pide escribir RESTAURAR y guarda antes una copia de lo actual.
cd "$(dirname "$0")/.."
if curl -s -m 2 http://127.0.0.1:8765/api/health >/dev/null; then echo "Apaga primero la oficina: scripts/stop.sh"; exit 1; fi
if [ -z "${1:-}" ]; then echo "Copias disponibles:"; .venv/bin/python -c "import sys; sys.path.insert(0,'backend'); from app import cli; cli.main(['','list'])"; echo; echo "Uso: scripts/restore.sh <nombre>"; exit 0; fi
.venv/bin/python -c "import sys; sys.path.insert(0,'backend'); from app import cli; sys.exit(cli.main(['','restore',sys.argv[1]]))" "$1"
