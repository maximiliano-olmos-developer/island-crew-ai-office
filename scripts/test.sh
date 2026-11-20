#!/bin/bash
# Ejecuta las pruebas automáticas (no tocan tus datos: usan una carpeta temporal).
cd "$(dirname "$0")/.."
.venv/bin/python -m pip install -q pytest==8.3.4
.venv/bin/python -m pytest tests -q
