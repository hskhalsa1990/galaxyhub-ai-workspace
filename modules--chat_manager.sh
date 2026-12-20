#!/data/data/com.termux/files/usr/bin/bash

BASE="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}"

while true
do
clear
echo "======================================="
echo "      GALAXYHUB MULTI AI CHAT"
echo "======================================="
echo
echo "1) Chat (AI Hub: Ollama / OpenRouter)"
echo "2) OpenRouter API key"
echo "3) Ollama models"
echo "0) Exit"
echo
read -r -p "Choice: " c || exit 0
case "$c" in
1) bash "$BASE/modules/ai_hub.sh" ;;
2) bash "$BASE/modules/openrouter_manager.sh" ;;
3) bash "$BASE/modules/ollama_manager.sh" ;;
0) exit 0 ;;
*) echo "Invalid"; sleep 1 ;;
esac
done
