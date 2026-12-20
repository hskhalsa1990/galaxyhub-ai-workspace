#!/data/data/com.termux/files/usr/bin/bash

CONFIG="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/config/openrouter.conf"
mkdir -p "$(dirname "$CONFIG")"

mask_key() {
    local k="$1"
    if [ "${#k}" -le 8 ]; then echo "********"; else echo "${k:0:4}...${k: -4}"; fi
}

while true
do
clear
echo "========== OPENROUTER =========="
echo
echo "1) Set API Key"
echo "2) Show Config (key is masked)"
echo "3) Delete API Key"
echo "0) Exit"
echo
read -r -p "Choice: " c || exit 0

case "$c" in
1)
    read -r -s -p "API Key (hidden): " k || exit 0; echo
    case "$k" in
        ""|*[[:space:]]*|*\"*|*\$*|*\`*|*\\*) echo "Key is empty or has characters that are not allowed."; sleep 2 ;;
        *)
            ( umask 077; printf 'OPENROUTER_KEY=%s\n' "$k" > "$CONFIG" )
            chmod 600 "$CONFIG" 2>/dev/null
            echo "Saved."; sleep 1 ;;
    esac
    ;;
2)
    k=$(grep -E '^OPENROUTER_KEY=' "$CONFIG" 2>/dev/null | head -1 | cut -d= -f2-)
    if [ -n "$k" ]; then echo "OPENROUTER_KEY=$(mask_key "$k")"; else echo "Not configured."; fi
    read -r -p "Press Enter..." _ || exit 0
    ;;
3)
    rm -f "$CONFIG"; echo "Deleted."; sleep 1
    ;;
0) exit 0 ;;
*) echo "Invalid"; sleep 1 ;;
esac
done
