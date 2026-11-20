#!/bin/bash
# Ejecuta las pruebas reales de la centralita (A–I) contra la oficina en marcha y muestra PASS/FAIL/NOT TESTED/BLOCKED.
cd "$(dirname "$0")/.."
TOKEN=$(cat data/owner.token 2>/dev/null) || { echo "Falta data/owner.token: abre la oficina una vez."; exit 1; }
API=http://127.0.0.1:8765
curl -s -m 3 "$API/api/health" >/dev/null || { echo "La oficina no está en marcha (ábrela o usa scripts/start.sh --sin-ventana)"; exit 1; }
curl -s -X POST -H "x-owner-token: $TOKEN" -H "content-type: application/json" -d "{\"only\": [${1:+\"$1\"}]}" "$API/api/pbx/tests" >/dev/null
echo "Pruebas en marcha (C–G hacen llamadas reales; unos 4 minutos)…"
for i in $(seq 1 120); do
  sleep 5
  R=$(curl -s -H "x-owner-token: $TOKEN" "$API/api/pbx/tests")
  echo "$R" | .venv/bin/python -c "import sys,json; d=json.load(sys.stdin); sys.exit(0 if not d['running'] else 1)" && break
  printf "."
done
echo
echo "$R" | .venv/bin/python -c "
import sys, json
d = json.load(sys.stdin)
for t in d['tests']:
    print(f\"{t['id']}  {t['result']:<11} {t['name']}\n    {t['detail']}\")
c = d.get('concurrency')
if c: print(f\"\nConcurrencia medida: {c}\")
" | tee docs/TELEFONIA_RESULTADOS.txt
echo "(Guardado en docs/TELEFONIA_RESULTADOS.txt)"
