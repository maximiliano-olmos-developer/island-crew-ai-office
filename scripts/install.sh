#!/bin/bash
# ISLAND CREW AI OFFICE — instalación en macOS (una sola vez). Coste de software: 0 €.
# No usa sudo, no borra nada y no toca otros proyectos.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
APP_NAME="Island Crew IA CALL CENTER SOFTWARE AND HARDWARE"
MODEL="${ICO_DEFAULT_MODEL:-qwen2.5:3b}"
say_step() { printf "\n\033[1;34m▶ %s\033[0m\n" "$1"; }
ok() { printf "  \033[32m✓\033[0m %s\n" "$1"; }
warn() { printf "  \033[33m!\033[0m %s\n" "$1"; }

say_step "1/7 Inspección del Mac"
MODEL_ID=$(sysctl -n hw.model 2>/dev/null || echo "?")
CPU=$(sysctl -n machdep.cpu.brand_string 2>/dev/null || uname -m)
RAM_GB=$(( $(sysctl -n hw.memsize 2>/dev/null || echo 0) / 1073741824 ))
OSV=$(sw_vers -productVersion 2>/dev/null || uname -r)
FREE_GB=$(df -g "$ROOT" | awk 'NR==2{print $4}')
T5=$(ls -d /Volumes/*T5* 2>/dev/null | head -1 || true)
mkdir -p docs data/logs
{
  echo "# Evaluación del hardware ($(date '+%Y-%m-%d %H:%M'))"
  echo "- Modelo: $MODEL_ID · CPU: $CPU · Arquitectura: $(uname -m)"
  echo "- RAM: ${RAM_GB} GB · macOS $OSV · Disco libre (proyecto): ${FREE_GB} GB"
  echo "- Disco externo T5: ${T5:-no conectado}"
  echo "- Python: $(command -v python3 || echo no) $(python3 --version 2>&1 || true)"
  echo "- Node: $(node --version 2>/dev/null || echo no) · Git: $(git --version 2>/dev/null || echo no) · Homebrew: $(command -v brew || echo no)"
  echo "- Docker: $(command -v docker || echo no) · Ollama: $(command -v ollama || ls -d /Applications/Ollama.app ~/Applications/Ollama.app 2>/dev/null || echo no)"
  echo "- Puertos ocupados 8765/11434: $(lsof -nP -iTCP:8765 -sTCP:LISTEN 2>/dev/null | tail -n +2 | awk '{print $1}' | head -1) / $(lsof -nP -iTCP:11434 -sTCP:LISTEN 2>/dev/null | tail -n +2 | awk '{print $1}' | head -1)"
  if [ "$RAM_GB" -ge 24 ]; then echo "- Decisión: modelo compartido de 7B posible; se instala $MODEL por defecto."; else echo "- Decisión: un único modelo compartido de 3B ($MODEL), 2 trabajos IA en paralelo, sin Docker."; fi
} > docs/HARDWARE.md
cat docs/HARDWARE.md | sed 's/^/  /'

say_step "2/7 Python"
PY=""
for c in python3.13 python3.12 python3.11 python3.10 /opt/homebrew/bin/python3 /usr/local/bin/python3 python3; do
  [ "$(command -v "$c" 2>/dev/null)" = "/usr/bin/python3" ] && ! xcode-select -p >/dev/null 2>&1 && continue
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)' 2>/dev/null; then PY="$(command -v "$c")"; break; fi
done
if [ -z "$PY" ]; then
  # El cliente no tiene Python: se descarga uno propio (uv + Python 3.11 independiente), sin administrador ni Homebrew.
  echo "  No hay Python en este Mac. Descargando uno propio (≈ 40 MB, gratuito)…"
  export PATH="$HOME/.local/bin:$PATH"
  command -v uv >/dev/null 2>&1 || curl -LsSf https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh >/dev/null 2>&1
  command -v uv >/dev/null 2>&1 || { echo "No se pudo descargar Python (¿sin conexión?). Reintenta con internet."; exit 1; }
  uv python install 3.11 >/dev/null 2>&1 || { echo "No se pudo instalar Python 3.11. Reintenta con internet."; exit 1; }
  PY="$(uv python find 3.11 2>/dev/null)"
  [ -x "$PY" ] || { echo "Python instalado pero no encontrado."; exit 1; }
fi
ok "Usando $PY ($("$PY" --version))"

say_step "3/7 Entorno y dependencias (solo dentro de esta carpeta)"
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -q -r requirements.txt
ok "Dependencias instaladas en .venv"

say_step "4/7 Configuración"
[ -f .env ] || cp .env.example .env
if [ -n "$T5" ]; then
  grep -q '^OLLAMA_MODELS=' .env || echo "OLLAMA_MODELS=\"$T5/IslandCrew/ollama_models\"" >> .env
  grep -q '^ICO_BACKUP_DIR=' .env || echo "ICO_BACKUP_DIR=\"$T5/IslandCrew/AI_OFFICE_backups\"" >> .env
  mkdir -p "$T5/IslandCrew/ollama_models" "$T5/IslandCrew/AI_OFFICE_backups"
  ok "Modelos IA y copias irán al disco T5 ($T5) para no llenar el disco interno"
else
  warn "T5 no conectado: modelos y copias se guardarán en el disco interno"
fi
set -a; . ./.env; set +a

say_step "5/7 IA local (Ollama, gratuito)"
OLL="$(command -v ollama || true)"
for c in /Applications/Ollama.app/Contents/Resources/ollama "$HOME/Applications/Ollama.app/Contents/Resources/ollama"; do [ -z "$OLL" ] && [ -x "$c" ] && OLL="$c"; done
if [ -z "$OLL" ]; then
  mkdir -p "$HOME/Applications"
  echo "  Descargando Ollama (≈ 200 MB)…"
  curl -fL --progress-bar -o /tmp/Ollama-darwin.zip https://github.com/ollama/ollama/releases/latest/download/Ollama-darwin.zip
  ditto -x -k /tmp/Ollama-darwin.zip "$HOME/Applications/" && rm -f /tmp/Ollama-darwin.zip
  OLL="$HOME/Applications/Ollama.app/Contents/Resources/ollama"
fi
ok "Ollama: $OLL"
if ! curl -s -m 2 http://127.0.0.1:11434/api/version >/dev/null; then
  nohup "$OLL" serve >> data/logs/ollama.log 2>&1 &
  for i in $(seq 1 30); do curl -s -m 1 http://127.0.0.1:11434/api/version >/dev/null && break; sleep 0.5; done
fi
if "$OLL" list 2>/dev/null | awk '{print $1}' | grep -qx "$MODEL"; then ok "Modelo $MODEL ya instalado"
else
  DEST="${OLLAMA_MODELS:-$HOME/.ollama}"; mkdir -p "$DEST"; DFREE=$(df -g "$DEST" | awk 'NR==2{print $4}')
  if [ "$DFREE" -lt 4 ]; then warn "Solo hay ${DFREE} GB libres en $DEST: conecta el T5 y vuelve a ejecutar este script"; else
    echo "  Descargando el modelo $MODEL (≈ 1,9 GB)…"; "$OLL" pull "$MODEL"; ok "Modelo $MODEL listo"; fi
fi

say_step "6/7 Comprobación rápida"
.venv/bin/python -c "import sys; sys.path.insert(0,'backend'); from app import db, agents; db.connect(); agents.seed(); print('  ✓ Base de datos y organigrama:', db.scalar('select count(*) from agents'), 'agentes')"

say_step "7/7 Icono de la aplicación"
APP="$HOME/Applications/$APP_NAME.app"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cat > "$APP/Contents/MacOS/IslandCrewOffice" <<LAUNCH
#!/bin/bash
cd "$ROOT"
exec "$ROOT/.venv/bin/python" "$ROOT/desktop/launcher.py" >> "$ROOT/data/logs/app.log" 2>&1
LAUNCH
chmod +x "$APP/Contents/MacOS/IslandCrewOffice"
cat > "$APP/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>$APP_NAME</string><key>CFBundleDisplayName</key><string>$APP_NAME</string>
  <key>CFBundleIdentifier</key><string>es.islandcrew.aioffice</string><key>CFBundleVersion</key><string>1.0.0</string>
  <key>CFBundleShortVersionString</key><string>1.0.0</string><key>CFBundleExecutable</key><string>IslandCrewOffice</string>
  <key>CFBundleIconFile</key><string>icon</string><key>CFBundlePackageType</key><string>APPL</string>
  <key>LSMinimumSystemVersion</key><string>11.0</string><key>NSHighResolutionCapable</key><true/>
  <key>NSMicrophoneUsageDescription</key><string>La centralita usa el micrófono para que hables con los agentes de voz.</string>
</dict></plist>
PLIST
ICONSET=$(mktemp -d)/icon.iconset; mkdir -p "$ICONSET"
for s in 16 32 128 256 512; do
  sips -z $s $s desktop/icon.png --out "$ICONSET/icon_${s}x${s}.png" >/dev/null
  sips -z $((s*2)) $((s*2)) desktop/icon.png --out "$ICONSET/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$ICONSET" -o "$APP/Contents/Resources/icon.icns" && ok "Icono creado"
ln -sfn "$APP" "$HOME/Desktop/$APP_NAME.app" 2>/dev/null || true
touch "$APP"
ok "Aplicación: $APP (y acceso directo en el Escritorio)"
printf "\n\033[1;32mListo.\033[0m Haz doble clic en «%s» (Escritorio o Aplicaciones). Se abre en su propia ventana.\n" "$APP_NAME"
printf "Voz de viva voz (opcional, gratis): scripts/install_voice.sh\n"
