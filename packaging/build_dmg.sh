#!/bin/bash
# Construye el instalador .dmg de ISLAND CREW IA CALL CENTER (se ejecuta en un Mac).
# Resultado: dist/Island-Crew-IA-Call-Center-<versión>.dmg
# NO incluye datos, claves (.env), bases de datos ni copias: solo el programa.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
VERSION="${1:-1.3.0}"
NAME="Island Crew IA CALL CENTER SOFTWARE AND HARDWARE"
INSTALLER="Instalar $NAME"
WORK="$(mktemp -d)"
STAGE="$WORK/stage"
APP="$STAGE/$INSTALLER.app"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources/payload" dist

echo "▶ Copiando el programa (sin datos ni claves)…"
rsync -a \
  --exclude '.git' --exclude '.venv' --exclude 'data' --exclude 'dist' --exclude '.env' \
  --exclude '__pycache__' --exclude '*.pyc' --exclude '*.antes_*' --exclude '*.antes' \
  --exclude '*.db' --exclude '*.db-shm' --exclude '*.db-wal' --exclude '*.pid' \
  --exclude '*.wav' --exclude '*.mp3' --exclude '.DS_Store' --exclude 'tests' \
  backend frontend scripts infrastructure desktop docs LICENSES \
  requirements.txt requirements-voice.txt README.md README.es.md ESTADO.md .env.example \
  "$APP/Contents/Resources/payload/"

# Defensa: abortar si se coló algo sensible
if find "$APP/Contents/Resources/payload" \( -name '.env' -o -name '*.db' -o -name 'owner.token' \) | grep -q .; then
  echo "✗ El paquete contiene archivos sensibles. Abortando."; exit 1
fi
if grep -rIl 'gsk_' "$APP/Contents/Resources/payload" 2>/dev/null | grep -q .; then
  echo "✗ Se encontró algo con aspecto de clave de API en el paquete. Abortando."; exit 1
fi

echo "▶ Creando la aplicación instaladora…"
cat > "$APP/Contents/MacOS/Instalador" <<'LAUNCH'
#!/bin/bash
RES="$(cd "$(dirname "$0")/../Resources" && pwd)"
DEST="${ICO_INSTALL_DIR:-$HOME/IslandCrewAIOffice}"
REAL="$HOME/Applications/Island Crew IA CALL CENTER SOFTWARE AND HARDWARE.app"
# Si ya está instalado, solo se abre.
if [ -x "$DEST/.venv/bin/python" ] && [ -d "$REAL" ]; then open "$REAL"; exit 0; fi
mkdir -p "$DEST"
# Copia/actualiza el programa sin tocar datos ni configuración existentes.
rsync -a --exclude data --exclude .env --exclude .venv "$RES/payload/" "$DEST/"
CMD="$(mktemp /tmp/ico_install.XXXXXX).command"
cat > "$CMD" <<EOF
#!/bin/bash
clear
echo "=== Instalando ISLAND CREW IA CALL CENTER ==="
echo "Puede tardar varios minutos (descarga la IA local y prepara la centralita)."
xcode-select -p >/dev/null 2>&1 || { echo "Faltan las Herramientas de Xcode (incluyen Python). Se abrirá su instalador; cuando termine, abre de nuevo 'Instalar Island Crew IA CALL CENTER SOFTWARE AND HARDWARE'."; xcode-select --install; read -p "Pulsa Enter para cerrar"; exit 1; }
cd "$DEST" && bash scripts/install.sh || { echo "La instalación falló. Mira el mensaje de arriba."; read -p "Pulsa Enter para cerrar"; exit 1; }
echo
echo "--- Centralita telefónica ---"
bash scripts/install_telephony.sh || echo "La centralita no se terminó de instalar (si falta Homebrew, instálalo y vuelve a abrir este instalador)."
echo
echo "Listo. Abre 'Island Crew IA CALL CENTER SOFTWARE AND HARDWARE' desde el Escritorio o Aplicaciones."
read -p "Pulsa Enter para cerrar"
EOF
chmod +x "$CMD"
open -a Terminal "$CMD"
LAUNCH
chmod +x "$APP/Contents/MacOS/Instalador"

cat > "$APP/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>$INSTALLER</string><key>CFBundleDisplayName</key><string>$INSTALLER</string>
  <key>CFBundleIdentifier</key><string>es.islandcrew.aioffice.installer</string><key>CFBundleVersion</key><string>$VERSION</string>
  <key>CFBundleShortVersionString</key><string>$VERSION</string><key>CFBundleExecutable</key><string>Instalador</string>
  <key>CFBundleIconFile</key><string>icon</string><key>CFBundlePackageType</key><string>APPL</string>
  <key>LSMinimumSystemVersion</key><string>11.0</string><key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST

ICONSET="$WORK/icon.iconset"; mkdir -p "$ICONSET"
for s in 16 32 128 256 512; do
  sips -z $s $s desktop/icon.png --out "$ICONSET/icon_${s}x${s}.png" >/dev/null
  sips -z $((s*2)) $((s*2)) desktop/icon.png --out "$ICONSET/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$ICONSET" -o "$APP/Contents/Resources/icon.icns"

cat > "$STAGE/LEEME.txt" <<TXT
ISLAND CREW IA CALL CENTER ${VERSION}
1) Abre «${INSTALLER}» con doble clic.
2) Si macOS dice que no puede verificar al desarrollador: clic derecho sobre la app > Abrir > Abrir.
3) Se abrirá Terminal y hará la instalación sola (varios minutos la primera vez).
4) Al terminar, abre «Island Crew IA CALL CENTER SOFTWARE AND HARDWARE» desde el Escritorio.
Datos y claves se guardan solo en tu Mac, nunca dentro de este instalador.
TXT
ln -s /Applications "$STAGE/Aplicaciones"

OUT="dist/Island-Crew-IA-Call-Center-$VERSION.dmg"
rm -f "$OUT"
hdiutil create -volname "$NAME" -srcfolder "$STAGE" -ov -format UDZO "$OUT" >/dev/null
rm -rf "$WORK"
echo "✓ Creado: $ROOT/$OUT ($(du -h "$OUT" | cut -f1))"
