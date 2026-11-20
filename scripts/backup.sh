#!/bin/bash
# Copia de seguridad (funciona con la oficina encendida o apagada). Va al T5 si está conectado.
cd "$(dirname "$0")/.."
.venv/bin/python -c "import sys; sys.path.insert(0,'backend'); from app import cli; sys.exit(cli.main(['','backup']))"
