#!/bin/bash
# Voz local opcional: reconocimiento de voz (faster-whisper) + micrófono. Gratis y sin internet tras la instalación.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] && { set -a; . ./.env; set +a; }
T5=$(ls -d /Volumes/*T5* 2>/dev/null | head -1 || true)
if [ -n "$T5" ]; then export HF_HOME="$T5/IslandCrew/whisper_cache"; grep -q '^HF_HOME=' .env 2>/dev/null || echo "HF_HOME=\"$HF_HOME\"" >> .env; fi
.venv/bin/python -m pip install -q -r requirements-voice.txt
.venv/bin/python - <<'PY'
from faster_whisper import WhisperModel
WhisperModel("base", device="cpu", compute_type="int8")
print("✓ Reconocimiento de voz listo (modelo base, ~145 MB)")
PY
echo "✓ Voz instalada. La primera vez que hables, macOS te pedirá permiso para el micrófono: acéptalo."
