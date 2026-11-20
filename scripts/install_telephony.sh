#!/bin/bash
# Centralita real (Asterisk) para ISLAND CREW AI OFFICE. Software gratuito: Colima (MIT), Docker CLI (Apache-2.0), Asterisk (GPL-2.0).
# Asterisk no tiene soporte nativo fiable en macOS: corre en una VM Linux ligera (2 CPU, 2 GB RAM, 6 GB disco).
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
step() { printf "\n\033[1;34m▶ %s\033[0m\n" "$1"; }
[ -x .venv/bin/python ] || { echo "Primero ejecuta: bash scripts/install.sh"; exit 1; }

step "1/5 Herramientas (Homebrew → Colima + Docker)"
BREW="$(command -v brew || ls /opt/homebrew/bin/brew 2>/dev/null || true)"
if [ -z "$BREW" ]; then
  echo "Falta Homebrew (gratuito). Instálalo pegando esto en Terminal (te pedirá tu contraseña de Mac) y vuelve a ejecutar este script:"
  echo '  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
  exit 2
fi
"$BREW" list colima >/dev/null 2>&1 || "$BREW" install colima
"$BREW" list docker >/dev/null 2>&1 || "$BREW" install docker
"$BREW" list docker-buildx >/dev/null 2>&1 || "$BREW" install docker-buildx || true
mkdir -p ~/.docker/cli-plugins && ln -sfn "$("$BREW" --prefix)/opt/docker-buildx/bin/docker-buildx" ~/.docker/cli-plugins/docker-buildx 2>/dev/null || true
echo "  ✓ colima $(colima version 2>/dev/null | head -1 | awk '{print $3}') · docker $(docker --version | awk '{print $3}')"

step "2/5 Voz local (reconocimiento de voz para entender a quien llama)"
bash scripts/install_voice.sh

step "3/5 Máquina virtual y Asterisk (la primera vez tarda unos minutos)"
.venv/bin/python -c "import sys; sys.path.insert(0,'backend'); from app import cli; sys.exit(cli.main(['','pbx-start']))"

step "4/5 Cuentas para tu softphone"
IP=$(colima ls -p ico -j 2>/dev/null | .venv/bin/python -c "import sys,json; [print(json.loads(l).get('address','')) for l in sys.stdin if l.strip()]" | head -1)
echo "  Servidor (dominio): ${IP:-desconocido}   Puerto: 5060   Transporte: UDP"
.venv/bin/python -c "import sys; sys.path.insert(0,'backend'); from app import cli; cli.main(['','pbx-accounts'])" | while IFS=$'\t' read -r u p l; do echo "  Usuario $u · contraseña $p · ($l)"; done

step "5/5 Siguiente paso"
echo "  1) Instala Linphone (gratis): https://www.linphone.org  → «Usar cuenta SIP» con el usuario 1001 y los datos de arriba."
echo "  2) Abre la oficina y en Centralita → Pruebas pulsa «Ejecutar todas»."
echo "  3) Desde Linphone marca 100 y habla con Lucía."
echo "  Resultado de las pruebas también por Terminal: bash scripts/test_telephony.sh"
