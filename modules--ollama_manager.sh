#!/data/data/com.termux/files/usr/bin/bash

# Ollama Manager: list, pull, remove models and show what is running.
# Model names are checked so a typed value can never be read as an option.

# valid_model NAME: letters, digits and . _ - : / @ only; no leading dash; max 120 chars.
valid_model() {
    case "$1" in
        ""|-*|*[!A-Za-z0-9._:/@-]*) return 1 ;;
    esac
    [ "${#1}" -le 120 ]
}

need_ollama() {
    if ! command -v ollama >/dev/null 2>&1; then
        echo "ollama is not installed or not on PATH."
        echo "Install it from https://ollama.com, then run 'ollama serve'."
        read -r -p "Press Enter..." _ || exit 0
        return 1
    fi
}

while true
do
clear
echo "========== OLLAMA MANAGER =========="
echo
echo "1) Show Models"
echo "2) Pull Model"
echo "3) Remove Model"
echo "4) Ollama Status"
echo "0) Exit"
echo

read -r -p "Choice: " c || exit 0

case "$c" in

1)
need_ollama && { ollama list; read -r -p "Press Enter..." _ || exit 0; }
;;

2)
need_ollama && {
read -r -p "Model (e.g. llama3.2): " m || exit 0
if valid_model "$m"; then ollama pull -- "$m"; else echo "Invalid model name."; fi
read -r -p "Press Enter..." _ || exit 0
}
;;

3)
need_ollama && {
ollama list
read -r -p "Model to remove: " m || exit 0
if valid_model "$m"; then
  read -r -p "Remove model '$m'? (y/N): " yn || exit 0
  if [ "$yn" = y ] || [ "$yn" = Y ]; then ollama rm -- "$m"; else echo "Kept."; fi
else echo "Invalid model name."; fi
read -r -p "Press Enter..." _ || exit 0
}
;;

4)
need_ollama && { ollama ps; read -r -p "Press Enter..." _ || exit 0; }
;;

0|q|Q)
exit 0
;;

*)
echo "Invalid"
sleep 1
;;

esac
done
