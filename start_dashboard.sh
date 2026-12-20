#!/data/data/com.termux/files/usr/bin/bash
# Terminal dashboard. Honours GALAXYHUB_HOME.
BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
export GALAXYHUB_HOME="$BASE"
export TERM="${TERM:-xterm-256color}"
export FORCE_COLOR=1
PY="${PYTHON:-python3}"; command -v "$PY" >/dev/null 2>&1 || PY=python
cd "$BASE" || { echo "Cannot open $BASE"; exit 1; }
exec "$PY" dashboard/ai_dashboard_v3.py
