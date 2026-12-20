#!/data/data/com.termux/files/usr/bin/bash

CONFIG="${GALAXYHUB_HOME:-$HOME/storage/shared/GalaxyHub}/config/galaxyhub.conf"

mkdir -p "$(dirname "$CONFIG")"

if [ ! -f "$CONFIG" ]; then
cat > "$CONFIG" <<CONFIGEOF
USERNAME=${USER:-user}
THEME=dark
DEFAULT_MODEL=Local-Engine
BACKEND_PORT=8000
DASHBOARD_PORT=8080
AUTO_UPDATE=false
LOGGING=true
RSS_ENABLED=true
MEMORY_ENABLED=true
CONFIGEOF
fi

while true
do
clear
echo "======================================"
echo "     GALAXYHUB CONFIG MANAGER"
echo "======================================"
echo
echo "1) View Configuration"
echo "2) Edit Configuration"
echo "3) Reset Default Config"
echo "4) Open Config File"
echo "0) Exit"
echo

read -r -p "Choice: " c || exit 0

case "$c" in

1)
clear
cat "$CONFIG"
echo
read -r -p "Press Enter..." _ || exit 0
;;

2)
"${EDITOR:-nano}" "$CONFIG"
;;

3)
read -r -p "Reset ALL settings to defaults? A copy is kept. (y/N): " yn || exit 0
if [ "$yn" != y ] && [ "$yn" != Y ]; then echo "Cancelled."; read -r -p "Press Enter..." _ || exit 0; continue; fi
cp -- "$CONFIG" "$CONFIG.$(date +%Y%m%d_%H%M%S).bak" 2>/dev/null
rm -f "$CONFIG"

cat > "$CONFIG" <<CONFIGEOF
USERNAME=${USER:-user}
THEME=dark
DEFAULT_MODEL=Local-Engine
BACKEND_PORT=8000
DASHBOARD_PORT=8080
AUTO_UPDATE=false
LOGGING=true
RSS_ENABLED=true
MEMORY_ENABLED=true
CONFIGEOF

echo
echo "Configuration Reset Complete."
read -r -p "Press Enter..." _ || exit 0
;;

4)
less "$CONFIG"
;;

0)
exit
;;

*)
echo "Invalid Choice"
sleep 1
;;

esac

done
