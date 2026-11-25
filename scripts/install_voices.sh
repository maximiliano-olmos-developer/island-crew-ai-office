#!/bin/bash
# Voces neuronales locales (Kokoro) para los agentes de la centralita. Gratis, sin conexión una vez descargadas.
# El modelo (~350 MB) se guarda en el disco T5 si está conectado; si no, en data/voces/kokoro.
set -e
cd "$(dirname "$0")/.."
echo "▶ 1/2 Librería de voz neuronal"
.venv/bin/pip install --quiet "kokoro-onnx==0.6.1"
if [ -d "/Volumes/T5 EVO" ]; then D="/Volumes/T5 EVO/IslandCrew/ai-office/voces/kokoro"; else D="data/voces/kokoro"; fi
mkdir -p "$D"
echo "▶ 2/2 Modelo de voces en: $D"
U=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -s "$D/kokoro-v1.0.onnx" ] || curl -fL --progress-bar -o "$D/kokoro-v1.0.onnx" "$U/kokoro-v1.0.onnx"
[ -s "$D/voices-v1.0.bin" ] || curl -fL --progress-bar -o "$D/voices-v1.0.bin" "$U/voices-v1.0.bin"
.venv/bin/python - <<PY
import os, time
os.environ["ICO_VOICES_DIR"] = "$D"
import sys; sys.path.insert(0, "backend")
from app import neuralvoice
t = time.time(); a, sr = neuralvoice.synth("Hola, gracias por llamar a Island Crew.", "kokoro:ef_dora")
print(f"  ✓ Voz neuronal lista ({len(a)/sr:.1f} s de audio en {time.time()-t:.1f} s)")
PY
echo "Listo. Reinicia la oficina para que los agentes usen sus voces nuevas."
