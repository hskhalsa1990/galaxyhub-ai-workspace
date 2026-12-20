#!/data/data/com.termux/files/usr/bin/bash

BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
export GALAXYHUB_HOME="$BASE"
# The Editor chosen in Settings is used by every module unless EDITOR is already set in your shell.
if [ -z "${EDITOR:-}" ] && [ -f "$BASE/core/safe.sh" ]; then
    . "$BASE/core/safe.sh"
    _ed=$(gh_conf_value "$BASE/config/galaxyhub.conf" EDITOR)
    case "$_ed" in
        ""|*[!A-Za-z0-9._-]*) ;;
        *) command -v "$_ed" >/dev/null 2>&1 && export EDITOR="$_ed" ;;
    esac
    unset _ed
fi
PY="${PYTHON:-python3}"; command -v "$PY" >/dev/null 2>&1 || PY=python

# run_module NAME: run modules/NAME.sh, or say clearly that it is missing.
run_module() {
    if [ -f "$BASE/modules/$1.sh" ]; then
        bash "$BASE/modules/$1.sh"
    else
        echo "Module '$1' not found in $BASE/modules"
        echo "Run 'More tools > Module checker' to create missing ones."
        read -r -p "Press Enter..." _ || exit 0
    fi
}

more_tools() {
    while true
    do
    clear
    echo "==========================================="
    echo "        GALAXYHUB MORE TOOLS"
    echo "==========================================="
    echo
    echo " 1) Multi AI Chat        7) Log Manager"
    echo " 2) Ollama Manager       8) Theme Manager"
    echo " 3) OpenRouter key       9) Search Engine"
    echo " 4) Open WebUI Manager  10) SQLite Manager"
    echo " 5) Analytics           11) Config Manager"
    echo " 6) Backup Manager      12) Module Checker"
    echo "13) Doctor (health check)"
    echo " 0) Back"
    echo
    read -r -p "Choose: " m || exit 0
    case "$m" in
    1) run_module chat_manager ;;
    2) run_module ollama_manager ;;
    3) run_module openrouter_manager ;;
    4) run_module openwebui_manager ;;
    5) run_module analytics ;;
    6) run_module backup_manager ;;
    7) run_module log_manager ;;
    8) run_module theme_manager ;;
    9) run_module search_engine ;;
    10) run_module sqlite_manager ;;
    11) run_module config_manager ;;
    12) run_module module_checker ;;
    13) run_module doctor ;;
    0) return ;;
    *) echo "Invalid Choice"; sleep 1 ;;
    esac
    done
}

while true
do
clear

echo "==========================================="
echo "        GALAXYHUB AI WORKSPACE"
echo "==========================================="
echo
echo " 1) AI Hub (chat)"
echo " 2) GitHub Manager"
echo " 3) Prompt Library"
echo " 4) Knowledge Vault"
echo " 5) RSS Manager"
echo " 6) Plugin Manager"
echo " 7) Download Manager"
echo " 8) AI Model Manager"
echo " 9) Settings"
echo "10) System Monitor"
echo "11) File Manager"
echo "12) Project Manager"
echo "13) AI Memory"
echo "14) Package Manager"
echo "15) Auto Update"
echo "16) Plugin SDK"
echo "17) Python Backend (API on port 8000)"
echo "18) HTML Dashboard (port 8080)"
echo "19) Version"
echo "20) More tools"
echo " 0) Exit"
echo

read -r -p "Choose: " c || exit 0

case "$c" in

1) run_module ai_hub ;;
2) run_module github_manager ;;
3) run_module prompt_library ;;
4) run_module knowledge_vault ;;
5) run_module rss_manager ;;
6) run_module plugin_manager ;;
7) run_module download_manager ;;
8) run_module model_manager ;;
9) run_module settings ;;
10) run_module system_monitor ;;
11) run_module file_manager ;;
12) run_module project_manager ;;
13) run_module ai_memory ;;
14) run_module package_manager ;;
15) run_module auto_update ;;
16) run_module plugin_sdk ;;
17) bash "$BASE/backend/python_backend.sh" ;;
18)
echo "Open http://127.0.0.1:8080 in your browser. Ctrl+C stops the server."
echo "The chat needs the backend (menu 17) running in another session."
( cd "$BASE/dashboard" && "$PY" -m http.server 8080 --bind 127.0.0.1 )
;;
19)
bash "$BASE/core/version.sh"
read -r -p "Press Enter..." _ || exit 0
;;
20) more_tools ;;
0|q|Q) exit 0 ;;
*)
echo "Invalid Choice"
sleep 1
;;
esac

done
