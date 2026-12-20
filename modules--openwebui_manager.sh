#!/data/data/com.termux/files/usr/bin/bash

CONFIG="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/config/openwebui.conf"

mkdir -p "${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/config"

if [ ! -f "$CONFIG" ]; then
cat > "$CONFIG" <<CONF
OPENWEBUI_PATH=$HOME/OpenWebUI
HOST=127.0.0.1
PORT=3000
CONF
fi

# Read values without executing the file (it can be edited by hand).
cfg() { grep -E "^$1=" "$CONFIG" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '"'; }
OPENWEBUI_PATH="$(cfg OPENWEBUI_PATH)"; HOST="$(cfg HOST)"; PORT="$(cfg PORT)"
: "${HOST:=127.0.0.1}" "${PORT:=3000}" "${OPENWEBUI_PATH:=$HOME/OpenWebUI}"
# The values are only printed as a command for you to run, but keep them to sane characters anyway.
case "$HOST" in *[!A-Za-z0-9.:-]*|"") HOST=127.0.0.1 ;; esac
case "$PORT" in *[!0-9]*|"") PORT=3000 ;; esac

while true
do
clear
echo "======================================="
echo "      GALAXYHUB OPEN WEBUI MANAGER"
echo "======================================="
echo
echo "1) Show Configuration"
echo "2) Edit Configuration"
echo "3) Show Start Command"
echo "4) Show Stop Command"
echo "5) Show Status"
echo "0) Exit"
echo

read -r -p "Choose: " ch || exit 0

case "$ch" in

1)
clear
cat "$CONFIG"
echo
read -r -p "Press Enter..." _ || exit 0
;;

2)
${EDITOR:-nano} "$CONFIG"
;;

3)
clear
echo "Run these commands:"
echo
printf 'cd %q\n' "$OPENWEBUI_PATH"
echo "open-webui serve --host $HOST --port $PORT"
echo
echo "Then open: http://$HOST:$PORT"
echo
read -r -p "Press Enter..." _ || exit 0
;;

4)
clear
echo "Stop:"
echo
echo "CTRL+C"
echo
echo "or"
echo
echo "pkill -f open-webui"
echo
read -r -p "Press Enter..." _ || exit 0
;;

5)
clear
pgrep -f open-webui >/dev/null \
&& echo "Open WebUI Running" \
|| echo "Open WebUI Not Running"
echo
read -r -p "Press Enter..." _ || exit 0
;;

0|q|Q)
exit 0
;;

*)
echo "Invalid Option"
sleep 1
;;

esac

done
