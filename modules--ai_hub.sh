#!/data/data/com.termux/files/usr/bin/bash

# AI Hub: chat with local or cloud models (memory-aware) and open the web UIs.
BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"
export GALAXYHUB_HOME="$BASE"
CLIENT="$BASE/core/chat_client.py"
CONF="$BASE/config/ai.conf"
PY="${PYTHON:-python3}"; command -v "$PY" >/dev/null 2>&1 || PY=python

# conf_get KEY DEFAULT: read KEY="value" from ai.conf without sourcing it.
conf_get() {
    local v
    v=$(grep -E "^$1=" "$CONF" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '"')
    echo "${v:-$2}"
}

conf_set() {
    local tmp; mkdir -p "$(dirname "$CONF")"; tmp=$(mktemp) || return 1
    grep -v "^$1=" "$CONF" 2>/dev/null > "$tmp"
    printf '%s="%s"\n' "$1" "$2" >> "$tmp"; mv "$tmp" "$CONF"
}

memory_count() {
    grep -c '^- \[' "$BASE/data/memory/ai_context.md" 2>/dev/null || echo 0
}

run_chat() {
    local provider="$1" flag=""
    [ "$(conf_get USE_MEMORY yes)" = "no" ] && flag="--no-memory"
    clear
    "$PY" "$CLIENT" "$provider" $flag
    read -r -p "Press Enter..." _ || exit 0
}

show_link() {
    echo; echo "$1"; echo "$2"
    read -r -p "Press Enter..." _ || exit 0
}

while true
do
clear
echo "========================================="
echo "          GALAXYHUB AI HUB"
echo "========================================="
echo
echo "Chat"
echo " 1) Chat with Ollama (local)"
echo " 2) Chat with OpenRouter (cloud)"
echo " 3) Ask one question (Ollama)"
echo
echo "Memory notes: $(memory_count) | send to AI: $(conf_get USE_MEMORY yes)"
echo " 4) Toggle memory on/off"
echo " 5) Choose models"
echo
echo "Web UIs"
echo " 6) Open WebUI   7) LibreChat   8) LobeChat"
echo " 9) AnythingLLM 10) OpenHands  11) ChatBox"
echo
echo " 0) Back"
echo
read -r -p "Choose: " ch || exit 0

case "$ch" in
1) run_chat ollama ;;
2) run_chat openrouter ;;
3)
    read -r -p "Question: " q || exit 0
    if [ -n "$q" ]; then
        flag=""; [ "$(conf_get USE_MEMORY yes)" = "no" ] && flag="--no-memory"
        "$PY" "$CLIENT" ollama $flag --once "$q"
    fi
    read -r -p "Press Enter..." _ || exit 0
    ;;
4)
    if [ "$(conf_get USE_MEMORY yes)" = "yes" ]; then conf_set USE_MEMORY no; else conf_set USE_MEMORY yes; fi
    ;;
5)
    echo "Ollama model     : $(conf_get OLLAMA_MODEL llama3.2)"
    echo "OpenRouter model : $(conf_get OPENROUTER_MODEL openrouter/auto)"
    read -r -p "New Ollama model (Enter to keep): " m || exit 0
    case "$m" in ""|*[!A-Za-z0-9._:/-]*) [ -n "$m" ] && { echo "Invalid name."; sleep 1; } ;; *) conf_set OLLAMA_MODEL "$m" ;; esac
    read -r -p "New OpenRouter model (Enter to keep): " m || exit 0
    case "$m" in ""|*[!A-Za-z0-9._:/-]*) [ -n "$m" ] && { echo "Invalid name."; sleep 1; } ;; *) conf_set OPENROUTER_MODEL "$m" ;; esac
    ;;
6) show_link "Open WebUI" "https://github.com/open-webui/open-webui" ;;
7) show_link "LibreChat" "https://github.com/danny-avila/LibreChat" ;;
8) show_link "LobeChat" "https://github.com/lobehub/lobe-chat" ;;
9) show_link "AnythingLLM" "https://github.com/Mintplex-Labs/anything-llm" ;;
10) show_link "OpenHands" "https://github.com/All-Hands-AI/OpenHands" ;;
11) show_link "ChatBox" "https://github.com/Bin-Huang/ChatBox" ;;
0) exit 0 ;;
*) echo "Invalid option"; sleep 1 ;;
esac

done
