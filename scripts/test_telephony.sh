#!/bin/bash
# Ejecuta las pruebas reales de la centralita (A–I) contra la oficina en marcha y muestra PASS/FAIL/NOT TESTED/BLOCKED.
cd "$(dirname "$0")/.."
PY=.venv/bin/python
TOKEN=$(cat data/owner.token 2>/dev/null) || { echo "Falta data/owner.token: abre la oficina una vez."; exit 1; }
API=http://127.0.0.1:8765
H=$(curl -s -m 3 "$API/api/health") || true
[ -z "$H" ] && { echo "✗ La oficina no está en marcha. Ábrela con su icono (o: bash scripts/start.sh --sin-ventana) y repite."; exit 1; }
WANT=$(grep -o 'VERSION = "[^"]*"' backend/app/config.py | cut -d'"' -f2)
RUN=$(echo "$H" | $PY -c "import sys,json; print(json.load(sys.stdin).get('version',''))")
if [ "$RUN" != "$WANT" ]; then
  echo "✗ La oficina abierta es la versión $RUN, pero la instalada es la $WANT (la que trae la centralita)."
  echo "  Cierra la ventana de la oficina, ábrela otra vez con su icono y repite este comando."
  exit 1
fi
command -v colima >/dev/null || { echo "✗ La centralita no está instalada. Ejecuta primero: bash scripts/install_telephony.sh"; exit 1; }
BODY="{\"only\": [${1:+\"$1\"}]}"
R=$(curl -s -X POST -H "x-owner-token: $TOKEN" -H "content-type: application/json" -d "$BODY" "$API/api/pbx/tests")
echo "$R" | grep -q '"started"' || { echo "✗ No se pudieron lanzar las pruebas: $R"; exit 1; }
echo "Pruebas en marcha (C–G hacen llamadas reales; unos 4-6 minutos)…"
for i in $(seq 1 150); do
  sleep 5
  R=$(curl -s -H "x-owner-token: $TOKEN" "$API/api/pbx/tests")
  STATE=$(echo "$R" | $PY -c "import sys,json
try:
    d=json.load(sys.stdin); print('run' if d.get('running') else 'done')
except Exception: print('err')")
  [ "$STATE" = "done" ] && break
  [ "$STATE" = "err" ] && { echo; echo "✗ Respuesta inesperada de la oficina: $R"; exit 1; }
  printf "."
done
echo
echo "$R" | $PY -c "
import sys, json
d = json.load(sys.stdin)
for t in d['tests']:
    print(f\"{t['id']}  {t['result']:<11} {t['name']}\n    {t['detail']}\")
c = d.get('concurrency')
if c: print(f\"\nConcurrencia medida: {c}\")
" | tee docs/TELEFONIA_RESULTADOS.txt
echo "(Guardado en docs/TELEFONIA_RESULTADOS.txt)"
