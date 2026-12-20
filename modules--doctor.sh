#!/data/data/com.termux/files/usr/bin/bash

# Doctor: checks that the tools GalaxyHub needs are present and tells you how to fix what is not.
BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
PY="${PYTHON:-python3}"; command -v "$PY" >/dev/null 2>&1 || PY=python
OLLAMA_URL="${OLLAMA_URL:-http://127.0.0.1:11434}"
BAD=0

ok()   { echo "  OK    $1"; }
warn() { echo "  WARN  $1"; }
bad()  { echo "  FAIL  $1"; BAD=$((BAD+1)); }

echo "=========================================="
echo "          GALAXYHUB DOCTOR"
echo "=========================================="
echo
echo "Folder: $BASE"
[ -d "$BASE" ] && ok "folder exists" || bad "folder missing (run galaxyhub_installer.sh)"
for d in modules core backend dashboard config data; do
    [ -d "$BASE/$d" ] || bad "missing folder: $d"
done

echo; echo "Tools"
if command -v "$PY" >/dev/null 2>&1; then ok "python: $("$PY" --version 2>&1)"; else bad "python not found (pkg install python)"; fi
command -v git >/dev/null 2>&1 && ok "git" || warn "git not found (GitHub Manager needs it: pkg install git)"
command -v curl >/dev/null 2>&1 && ok "curl" || warn "curl not found (pkg install curl)"
command -v sqlite3 >/dev/null 2>&1 && ok "sqlite3" || warn "sqlite3 not found (SQLite Manager needs it)"
command -v ollama >/dev/null 2>&1 && ok "ollama installed" || warn "ollama not installed (local chat only)"

echo; echo "Services"
if command -v curl >/dev/null 2>&1; then
    curl -fsS -m 2 "$OLLAMA_URL/api/tags" >/dev/null 2>&1 && ok "Ollama answering at $OLLAMA_URL" || warn "Ollama not answering (start it: ollama serve)"
    curl -fsS -m 2 "http://127.0.0.1:${GALAXYHUB_PORT:-8000}/health" >/dev/null 2>&1 && ok "GalaxyHub backend running" || warn "backend not running (menu 17)"
fi

echo; echo "Settings"
KEY="$BASE/config/openrouter.conf"
if [ -f "$KEY" ]; then
    mode=$(stat -c %a "$KEY" 2>/dev/null)
    [ -z "$mode" ] || [ "$mode" = 600 ] && ok "OpenRouter key stored privately" || warn "OpenRouter key file mode is $mode (run: chmod 600 $KEY)"
else
    warn "no OpenRouter key set (optional)"
fi
n=$(grep -c . "$BASE/data/memory/notes.txt" 2>/dev/null || echo 0)
ok "memory notes: $n"

echo; echo "Scripts"
fails=0
for f in "$BASE"/modules/*.sh "$BASE"/core/*.sh "$BASE"/start.sh; do
    [ -f "$f" ] || continue
    bash -n "$f" 2>/dev/null || { bad "syntax error: ${f#$BASE/}"; fails=1; }
done
[ $fails -eq 0 ] && ok "all scripts parse"

echo
if [ $BAD -eq 0 ]; then echo "Result: healthy"; else echo "Result: $BAD problem(s) to fix"; fi
[ -t 0 ] && read -r -p "Press Enter..." _
exit $BAD
