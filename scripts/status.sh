#!/bin/bash
# Comprobación de salud de la oficina y la IA local.
cd "$(dirname "$0")/.."
H=$(curl -s -m 3 http://127.0.0.1:8765/api/health || true)
if [ -z "$H" ]; then echo "✗ Oficina: detenida (scripts/start.sh para arrancarla)"; else
  echo "✓ Oficina: en marcha → $H"; fi
if curl -s -m 2 http://127.0.0.1:11434/api/version >/dev/null; then echo "✓ IA local (Ollama): en marcha"; else echo "✗ IA local (Ollama): detenida"; fi
.venv/bin/python -c "import sys; sys.path.insert(0,'backend'); from app import cli; cli.main(['','status'])" 2>/dev/null | head -12
if command -v colima >/dev/null 2>&1; then
  .venv/bin/python -c "import sys; sys.path.insert(0,'backend'); from app import cli; cli.main(['','pbx-status'])" 2>/dev/null
else echo "· Centralita: no instalada (bash scripts/install_telephony.sh)"; fi
