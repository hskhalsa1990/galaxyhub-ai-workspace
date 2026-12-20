#!/data/data/com.termux/files/usr/bin/bash

BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
export GALAXYHUB_HOME="$BASE"
PY="${PYTHON:-python3}"; command -v "$PY" >/dev/null 2>&1 || PY=python

cd "$BASE/backend" && "$PY" python_backend.py
